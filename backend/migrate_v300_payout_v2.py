"""
V3.0.0 支出台账大版本迁移 — 家庭装修费用管理系统
新模型：阶段(decor_payout_stages) → 分类(decor_payout_categories) → 费用(decor_payout_expenses)
        → 付款(decor_payout_payments) / 退款(decor_payout_refunds)；图片表扩展 owner
旧模型 decor_payout_items / decor_payout_records 原样保留（不删不改），
数据复制迁移进新模型（独立"历史账（升级前）"阶段，幂等标记防重复迁移）。

用法（容器内执行）：
  python migrate_v300_payout_v2.py        # 执行
  python migrate_v300_payout_v2.py dry    # 只打印计划
  python migrate_v300_payout_v2.py revert # 删新表回退（会丢弃新模型数据；旧表从未被动过）
"""

import asyncio
import sys

import asyncpg

sys.path.insert(0, ".")
from config import settings  # noqa: E402

S = settings.DB_PROJECT_SCHEMA

# ---------------- 预置：14 阶段及分类 ----------------
PRESET_STAGES: list[tuple[str, list[str]]] = [
    ("前期设计及准备", ["装修设计费", "设计定金", "设计尾款", "量房费用", "物业装修押金", "垃圾清运费", "其他前期费用"]),
    ("拆改及基础工程", ["拆除工程", "墙体改造", "新建墙体", "垃圾清运", "水电定位", "其他基础工程"]),
    ("水电工程", ["水电材料", "水电人工", "强电改造", "弱电改造", "网络布线", "开关插座底盒", "其他水电费用"]),
    ("防水及泥瓦工程", ["防水材料", "防水施工", "瓷砖采购", "瓷砖加工", "瓷砖铺贴人工", "水泥沙子", "美缝", "其他泥瓦费用"]),
    ("木工及吊顶工程", ["吊顶材料", "吊顶人工", "定制柜体", "木作材料", "其他木工费用"]),
    ("油漆及墙面工程", ["墙面基层处理", "腻子", "乳胶漆", "墙面施工人工", "艺术漆", "其他墙面费用"]),
    ("门窗及定制安装", ["入户门", "室内门", "门套", "窗户", "玻璃", "全屋定制", "衣柜", "橱柜", "浴室柜", "其他定制费用"]),
    ("卫浴及五金", ["马桶", "花洒", "浴室柜", "水龙头", "地漏", "淋浴房", "五金挂件", "其他卫浴费用"]),
    ("厨房及电器", ["橱柜", "烟机灶具", "洗碗机", "蒸烤箱", "冰箱", "净水设备", "其他厨房电器"]),
    ("灯具及电气设备", ["主灯", "筒灯", "射灯", "灯带", "智能开关", "智能控制设备", "其他灯具费用"]),
    ("全屋智能及网络", ["光猫及网络设备", "路由器", "AC控制器", "无线AP", "交换机", "摄像头", "NAS及存储设备",
                   "智能网关", "智能窗帘", "电动隔断", "智能传感器", "其他智能设备"]),
    ("家具及软装", ["沙发", "床", "床垫", "餐桌椅", "茶几", "窗帘", "地毯", "装饰画", "家居装饰", "其他家具软装"]),
    ("楼梯及庭院工程", ["楼梯改造", "楼梯扶手", "庭院设计", "庭院硬装", "庭院绿化", "户外灯光", "户外家具",
                   "庭院排水", "其他庭院费用"]),
    ("其他及不可预见费用", ["临时采购", "运输费", "安装费", "维修费", "返工费用", "其他杂项"]),
]

HISTORY_STAGE_NAME = "历史账（升级前）"


async def connect():
    return await asyncpg.connect(
        host=settings.DB_HOST, port=settings.DB_PORT,
        database=settings.DB_NAME, user=settings.DB_USER,
        password=settings.DB_PASSWORD,
    )


async def table_exists(conn, schema, table):
    return await conn.fetchval(
        "SELECT EXISTS (SELECT 1 FROM information_schema.tables "
        "WHERE table_schema = $1 AND table_name = $2 AND table_type = 'BASE TABLE')",
        schema, table)


async def get_setting(conn, key):
    try:
        return await conn.fetchval(f"SELECT value FROM {S}.decor_payout_settings WHERE key = $1", key)
    except asyncpg.UndefinedTableError:
        return None


async def run(mode):
    dry = mode == "dry"
    conn = await connect()
    try:
        print(f"连接 {settings.DB_HOST}:{settings.DB_PORT}/{settings.DB_NAME}，schema: {S}")
        print(("【试运行】" if dry else "") + "V3.0.0 迁移开始")

        # 1. 建表（幂等）
        if not dry:
            await conn.execute(f"""
                CREATE TABLE IF NOT EXISTS {S}.decor_payout_stages (
                    id          UUID PRIMARY KEY DEFAULT gen_random_uuid(),
                    name        VARCHAR(50) NOT NULL,
                    sort_order  INT NOT NULL DEFAULT 99,
                    is_active   BOOLEAN NOT NULL DEFAULT TRUE,
                    remark      TEXT,
                    created_at  TIMESTAMPTZ DEFAULT now(),
                    updated_at  TIMESTAMPTZ DEFAULT now(),
                    UNIQUE(name)
                )""")
            await conn.execute(f"""
                CREATE TABLE IF NOT EXISTS {S}.decor_payout_categories (
                    id          UUID PRIMARY KEY DEFAULT gen_random_uuid(),
                    stage_id    UUID NOT NULL REFERENCES {S}.decor_payout_stages(id) ON DELETE CASCADE,
                    name        VARCHAR(50) NOT NULL,
                    sort_order  INT NOT NULL DEFAULT 99,
                    is_active   BOOLEAN NOT NULL DEFAULT TRUE,
                    created_at  TIMESTAMPTZ DEFAULT now(),
                    updated_at  TIMESTAMPTZ DEFAULT now(),
                    UNIQUE(stage_id, name)
                )""")
            await conn.execute(f"""
                CREATE TABLE IF NOT EXISTS {S}.decor_payout_expenses (
                    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
                    stage_id        UUID REFERENCES {S}.decor_payout_stages(id) ON DELETE SET NULL,
                    category_id     UUID REFERENCES {S}.decor_payout_categories(id) ON DELETE SET NULL,
                    name            VARCHAR(100) NOT NULL,
                    vendor          VARCHAR(100),
                    contract_amount NUMERIC(12,2) NOT NULL DEFAULT 0,
                    expense_date    DATE,
                    remark          TEXT,
                    operator        VARCHAR(50),
                    created_at      TIMESTAMPTZ DEFAULT now(),
                    updated_at      TIMESTAMPTZ DEFAULT now()
                )""")
            await conn.execute(f"""
                CREATE TABLE IF NOT EXISTS {S}.decor_payout_payments (
                    id          UUID PRIMARY KEY DEFAULT gen_random_uuid(),
                    expense_id  UUID NOT NULL REFERENCES {S}.decor_payout_expenses(id) ON DELETE CASCADE,
                    pay_type    VARCHAR(20) NOT NULL DEFAULT '其他付款',
                    amount      NUMERIC(12,2) NOT NULL,
                    pay_date    DATE NOT NULL,
                    pay_method  VARCHAR(30),
                    remark      TEXT,
                    operator    VARCHAR(50),
                    created_at  TIMESTAMPTZ DEFAULT now(),
                    updated_at  TIMESTAMPTZ DEFAULT now()
                )""")
            await conn.execute(f"""
                CREATE TABLE IF NOT EXISTS {S}.decor_payout_refunds (
                    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
                    expense_id      UUID REFERENCES {S}.decor_payout_expenses(id) ON DELETE SET NULL,
                    stage_id        UUID REFERENCES {S}.decor_payout_stages(id) ON DELETE SET NULL,
                    name            VARCHAR(100) NOT NULL,
                    refund_source   VARCHAR(100),
                    amount          NUMERIC(12,2) NOT NULL,
                    refund_date     DATE NOT NULL,
                    refund_method   VARCHAR(30),
                    remark          TEXT,
                    operator        VARCHAR(50),
                    created_at      TIMESTAMPTZ DEFAULT now(),
                    updated_at      TIMESTAMPTZ DEFAULT now()
                )""")
            await conn.execute("CREATE INDEX IF NOT EXISTS idx_po_exp_stage ON "
                               f"{S}.decor_payout_expenses(stage_id)")
            await conn.execute("CREATE INDEX IF NOT EXISTS idx_po_exp_cat ON "
                               f"{S}.decor_payout_expenses(category_id)")
            await conn.execute("CREATE INDEX IF NOT EXISTS idx_po_pay_exp ON "
                               f"{S}.decor_payout_payments(pay_date)")
            await conn.execute("CREATE INDEX IF NOT EXISTS idx_po_refund_date ON "
                               f"{S}.decor_payout_refunds(refund_date)")
            print("  = 5 张新表 + 4 个索引就绪")
        else:
            print("  [dry] 将创建 stages/categories/expenses/payments/refunds 5 张表")

        # 2. 图片表扩展 owner（幂等）
        if not dry:
            await conn.execute(f"""
                ALTER TABLE {S}.decor_payout_images
                ADD COLUMN IF NOT EXISTS owner_type VARCHAR(20) NOT NULL DEFAULT 'record',
                ADD COLUMN IF NOT EXISTS owner_id UUID""")
            await conn.execute(f"CREATE INDEX IF NOT EXISTS idx_po_images_owner "
                                f"ON {S}.decor_payout_images(owner_type, owner_id)")
            print("  = 图片表 owner_type/owner_id 扩展就绪")

        # 3. 预置阶段与分类（仅当空表时插入，幂等；dry 首跑表未建，跳过查询不报错）
        try:
            n_stages = await conn.fetchval(f"SELECT count(*) FROM {S}.decor_payout_stages")
        except asyncpg.UndefinedTableError:
            n_stages = None
        if not dry and n_stages == 0:
            for i, (stage_name, cats) in enumerate(PRESET_STAGES, 1):
                sid = await conn.fetchval(
                    f"INSERT INTO {S}.decor_payout_stages (name, sort_order) "
                    f"VALUES ($1, $2) RETURNING id", stage_name, i)
                for j, c in enumerate(cats, 1):
                    await conn.execute(
                        f"INSERT INTO {S}.decor_payout_categories (stage_id, name, sort_order) "
                        f"VALUES ($1, $2, $3)", sid, c, j)
            print(f"  = 预置 {len(PRESET_STAGES)} 个阶段、"
                  f"{sum(len(c) for _, c in PRESET_STAGES)} 个分类")
        elif n_stages:
            print(f"  = stages 已有 {n_stages} 行，跳过预置")
        else:
            print(f"  [dry] 新表未建：将预置 {len(PRESET_STAGES)} 个阶段、"
                  f"{sum(len(c) for _, c in PRESET_STAGES)} 个分类")

        # 4. 旧条目/支付迁移（幂等：settings 标记）
        done = await get_setting(conn, "v3_migrated_items")
        n_items = 0
        if not done:
            n_items = await conn.fetchval(f"SELECT count(*) FROM {S}.decor_payout_items")
            if n_items and not dry:
                # 历史阶段（排最后）
                hist_id = await conn.fetchval(
                    f"SELECT id FROM {S}.decor_payout_stages WHERE name = $1", HISTORY_STAGE_NAME)
                if not hist_id:
                    hist_id = await conn.fetchval(
                        f"INSERT INTO {S}.decor_payout_stages (name, sort_order, remark) "
                        f"VALUES ($1, 99, '升级前旧台账数据自动迁移，可自行重新归类') RETURNING id",
                        HISTORY_STAGE_NAME)
                items = await conn.fetch(
                    f"SELECT * FROM {S}.decor_payout_items ORDER BY seq")
                rec_map = {}  # 旧record id -> 新expense id
                for it in items:
                    remark = it["remark"] or ""
                    if it["is_estimate"]:
                        remark = ("（升级前预估条目）" + remark).strip()
                    exp_id = await conn.fetchval(f"""
                        INSERT INTO {S}.decor_payout_expenses
                            (stage_id, name, contract_amount, expense_date, remark, operator, created_at)
                        VALUES ($1, $2, $3, $4, $5, $6, $7) RETURNING id""",
                        hist_id, it["name"], it["total_amount"],
                        (it["created_at"] or "").date() if it["created_at"] else None,
                        remark, it["operator"], it["created_at"])
                    recs = await conn.fetch(
                        f"SELECT * FROM {S}.decor_payout_records WHERE item_id = $1 ORDER BY payment_date", it["id"])
                    n_pay = 0
                    for r in recs:
                        await conn.execute(f"""
                            INSERT INTO {S}.decor_payout_payments
                                (expense_id, pay_type, amount, pay_date, remark, operator, created_at)
                            VALUES ($1, '其他付款', $2, $3, $4, $5, $6)""",
                            exp_id, r["amount"], r["payment_date"], r["remark"], r["operator"], r["created_at"])
                        rec_map[str(r["id"])] = str(exp_id)
                        n_pay += 1
                    # 该条目的旧凭证图转挂到新费用
                    await conn.execute(f"""
                        UPDATE {S}.decor_payout_images
                        SET owner_type = 'expense', owner_id = $1
                        WHERE record_id = ANY($2::uuid[])""",
                        exp_id, [r["id"] for r in recs]) if recs else None
                    print(f"  [迁移] 旧条目 #{it['seq']}「{it['name']}」→ 新费用 + {n_pay} 笔付款")
                await conn.execute(f"""
                    INSERT INTO {S}.decor_payout_settings (key, value, updated_at)
                    VALUES ('v3_migrated_items', 'done', now())
                    ON CONFLICT (key) DO NOTHING""")
                print(f"  = 旧数据迁移完成：{n_items} 条目已复制到「{HISTORY_STAGE_NAME}」")
        elif done:
            print("  = 旧数据此前已迁移过，跳过")

        if dry:
            n_items = n_items or await conn.fetchval(f"SELECT count(*) FROM {S}.decor_payout_items")
            print(f"\n【试运行】未修改数据库。旧条目 {n_items} 条将要复制迁移。")
            print("正式执行：python migrate_v300_payout_v2.py")
            return

        # 复核
        for t in ("stages", "categories", "expenses", "payments", "refunds"):
            n = await conn.fetchval(f"SELECT count(*) FROM {S}.decor_payout_{t}")
            print(f"  * {t}: {n} 行")
        print("\nV3.0.0 迁移完成。")
    finally:
        await conn.close()


async def revert():
    conn = await connect()
    try:
        print(f"回退：删除 V3 新表（{S}）。注意：会丢弃新模型里录入的数据；旧表从未被修改。")
        for t in ("payments", "refunds", "expenses", "categories", "stages"):
            await conn.execute(f"DROP TABLE IF EXISTS {S}.decor_payout_{t} CASCADE")
            print(f"  - decor_payout_{t} 已删除")
        await conn.execute(f"""DELETE FROM {S}.decor_payout_settings WHERE key = 'v3_migrated_items'""")
        await conn.execute(f"""UPDATE {S}.decor_payout_images
                               SET owner_type = 'record', owner_id = NULL
                               WHERE owner_type IN ('expense','refund')""")
        print("  - v3 迁移标记与图片 owner 已复位")
        print("回退完成（旧 items/records/images 原样保留）。")
    finally:
        await conn.close()


def main():
    mode = (sys.argv[1] if len(sys.argv) > 1 else "migrate").lower()
    asyncio.run(run(mode) if mode != "revert" else revert())


if __name__ == "__main__":
    main()
