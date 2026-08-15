"""
knowledge_service.py — 装修知识智能关联服务 (D8.10)

职责：
1. 启动时加载 rag_index.json 到内存
2. 提供阶段/任务/材料/问题四种知识匹配
3. 纯规则关键词匹配，不接入外部 AI

匹配逻辑：
- 阶段匹配：stage_name → 映射到知识 stage 分类 → 按风险等级排序返回 top5
- 任务匹配：task.knowledge_ids 优先（模板预设），否则用 task.name 关键词匹配
- 材料匹配：material_name 关键词匹配 rag_index 的 material_tags + keywords
- 问题匹配：issue.title 关键词匹配 rag_index 的 keywords + question_tags
"""

import json
import os
import re
from typing import Optional

# ============ 常量 ============

_DATA_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "data")
_RAG_INDEX_PATH = os.path.join(_DATA_DIR, "rag_index.json")
_KNOWLEDGE_NODES_PATH = os.path.join(_DATA_DIR, "knowledge_nodes.json")

MAX_RECOMMENDATIONS = 5

# 装修阶段名称 → 知识库 stage 分类的映射
# 系统阶段名（stage_instances.name）→ 知识库阶段分类（rag_index.stage）
_STAGE_KNOWLEDGE_MAP = {
    "收房验房": ["毛坯房收房", "验收标准"],
    "设计规划": ["装修设计"],
    "装修准备": ["装修管理与合同", "装修设计"],
    "拆改施工": ["施工工程"],
    "水电施工": ["施工工程"],
    "防水施工": ["施工工程"],
    "泥瓦施工": ["施工工程"],
    "木工施工": ["施工工程"],
    "油漆施工": ["施工工程"],
    "安装阶段": ["施工工程", "家具家电"],
    "家具家电": ["家具家电"],
    "开荒入住": ["入住维护"],
    "售后维护": ["入住维护"],
}

# 通用匹配关键词池（用于 task/issue/material 名称与知识节点关键词的交叉匹配）
_COMMON_KEYWORDS = {
    "验收": ["验收", "检查", "核验", "查验", "闭水", "试压"],
    "防水": ["防水", "闭水", "渗漏", "漏水", "卫生间防水"],
    "水电": ["水电", "电路", "插座", "开关", "线路", "强弱电", "给排水"],
    "瓷砖": ["瓷砖", "贴砖", "留缝", "空鼓", "排版", "地砖", "墙砖"],
    "涂料": ["涂料", "油漆", "乳胶漆", "墙漆", "刷漆"],
    "木工": ["木工", "吊顶", "柜体", "木作"],
    "门窗": ["门窗", "门", "窗", "玻璃", "推拉门"],
    "合同": ["合同", "报价", "增项", "变更", "付款"],
    "设计": ["设计", "方案", "布局", "动线", "尺寸"],
    "材料": ["材料", "选购", "主材", "辅材", "品牌"],
    "预算": ["预算", "费用", "报价", "成本", "超支"],
    "安装": ["安装", "橱柜", "卫浴", "灯具", "开关"],
    "环保": ["环保", "甲醛", "异味", "VOC", "检测"],
    "监理": ["监理", "质检", "巡查", "整改"],
}

# ============ 全局索引 ============

_rag_nodes: list[dict] = []       # 全量节点列表（检索索引，轻量字段）
_kn_nodes: dict[str, dict] = {}   # 完整知识节点映射（knowledge_nodes.json，含正文）
_rag_loaded: bool = False


def _ensure_loaded():
    """确保索引已加载到内存"""
    global _rag_nodes, _kn_nodes, _rag_loaded
    if _rag_loaded:
        return

    # 1. 加载检索索引（轻量字段，用于匹配/搜索）
    if os.path.exists(_RAG_INDEX_PATH):
        try:
            with open(_RAG_INDEX_PATH, "r", encoding="utf-8") as f:
                data = json.load(f)
            _rag_nodes = data.get("index", [])
        except Exception:
            _rag_nodes = []

    # 2. 加载完整知识节点（含正文内容，用于详情页展示）
    if os.path.exists(_KNOWLEDGE_NODES_PATH):
        try:
            with open(_KNOWLEDGE_NODES_PATH, "r", encoding="utf-8") as f:
                kn_list = json.load(f)
            if isinstance(kn_list, list):
                for n in kn_list:
                    nid = n.get("编号", "")
                    if nid:
                        _kn_nodes[nid] = n
        except Exception:
            _kn_nodes = {}

    _rag_loaded = True


# ============ 匹配工具函数 ============

def _score_node(node: dict, search_terms: list[str]) -> int:
    """
    计算节点与搜索词的匹配得分。
    搜索词匹配 node.keywords / node.question_tags / node.title 的次数。
    """
    score = 0
    title = node.get("title", "")
    keywords = node.get("keywords", [])
    q_tags = node.get("question_tags", [])
    mat_tags = node.get("material_tags", [])
    con_tags = node.get("construction_tags", [])

    all_searchable = [title] + keywords + q_tags + mat_tags + con_tags
    all_text = " ".join(all_searchable).lower()

    for term in search_terms:
        t = term.lower().strip()
        if not t:
            continue
        # 精确匹配关键词数组
        for kw in keywords:
            if kw.lower() == t:
                score += 3  # 关键词精确命中权重高
                break
        # 标题包含
        if t in title.lower():
            score += 2
        # 全文包含
        if t in all_text:
            score += 1

    return score


def _rank_by_risk(node: dict) -> int:
    """按风险等级排序：高=3, 中=2, 低=1, 其他=0"""
    risk = node.get("risk", "")
    if "高" in risk:
        return 3
    elif "中" in risk:
        return 2
    elif "低" in risk:
        return 1
    return 0


def _format_node(node: dict) -> dict:
    """格式化输出节点"""
    return {
        "id": node.get("id", ""),
        "title": node.get("title", ""),
        "stage": node.get("stage", ""),
        "category": node.get("category", ""),
        "risk": node.get("risk", ""),
        "source_level": node.get("source_level", ""),
        "question_tags": node.get("question_tags", []),
    }


def _expand_terms(name: str) -> list[str]:
    """从名称中扩展搜索词"""
    terms = [name]
    # 从通用关键词池中查找额外匹配词
    for _category, keywords in _COMMON_KEYWORDS.items():
        for kw in keywords:
            if kw in name:
                terms.extend(keywords)
                break
    return list(set(terms))


# ============ 对外接口 ============

def match_by_stage(stage_name: str) -> list[dict]:
    """
    阶段知识推荐：根据阶段名匹配知识节点。

    优先使用 _STAGE_KNOWLEDGE_MAP 映射，若无映射则用关键词匹配。
    返回最多 MAX_RECOMMENDATIONS 条，按风险等级排序。
    """
    _ensure_loaded()
    if not _rag_nodes:
        return []

    # 1. 通过映射表找到知识库的阶段分类
    knowledge_stages = _STAGE_KNOWLEDGE_MAP.get(stage_name, [])

    candidates = []
    if knowledge_stages:
        # 映射命中：按知识库阶段分类筛选
        for node in _rag_nodes:
            if node.get("stage", "") in knowledge_stages:
                candidates.append(node)
    else:
        # 无映射：用阶段名关键词匹配
        search_terms = _expand_terms(stage_name)
        for node in _rag_nodes:
            score = _score_node(node, search_terms)
            if score > 0:
                candidates.append((node, score))
        candidates.sort(key=lambda x: (-x[1], -_rank_by_risk(x[0])))
        candidates = [c[0] for c in candidates]

    # 按风险等级排序
    candidates.sort(key=lambda n: -_rank_by_risk(n))

    # 去重（同标题只保留一个）
    seen_titles = set()
    unique = []
    for n in candidates:
        t = n.get("title", "")
        if t not in seen_titles:
            seen_titles.add(t)
            unique.append(n)
        if len(unique) >= MAX_RECOMMENDATIONS:
            break

    return [_format_node(n) for n in unique]


def match_by_task(task_name: str, knowledge_ids: Optional[list[str]] = None) -> list[dict]:
    """
    任务知识推荐：优先使用预设 knowledge_ids，否则用关键词匹配。

    knowledge_ids 来自 task_instances.knowledge_ids（模板预设的 KN 编号列表）。
    """
    _ensure_loaded()

    results = []

    # 1. 优先使用预设 KN 编号
    if knowledge_ids:
        id_set = set(knowledge_ids)
        for node in _rag_nodes:
            if node.get("id", "") in id_set:
                results.append(node)

    # 2. 不足 MAX_RECOMMENDATIONS 时用关键词补充
    if len(results) < MAX_RECOMMENDATIONS:
        search_terms = _expand_terms(task_name)
        scored = []
        existing_ids = {n.get("id") for n in results}
        for node in _rag_nodes:
            if node.get("id") in existing_ids:
                continue
            score = _score_node(node, search_terms)
            if score > 0:
                scored.append((node, score))
        scored.sort(key=lambda x: (-x[1], -_rank_by_risk(x[0])))
        for n, _ in scored:
            results.append(n)
            if len(results) >= MAX_RECOMMENDATIONS:
                break

    # 去重
    seen = set()
    unique = []
    for n in results:
        nid = n.get("id", "")
        if nid not in seen:
            seen.add(nid)
            unique.append(n)

    return [_format_node(n) for n in unique[:MAX_RECOMMENDATIONS]]


def match_by_material(material_name: str) -> list[dict]:
    """
    材料知识推荐：根据材料名匹配知识节点。

    优先匹配 material_tags，其次匹配 keywords + 标题。
    """
    _ensure_loaded()
    if not _rag_nodes:
        return []

    search_terms = _expand_terms(material_name)

    candidates = []
    for node in _rag_nodes:
        score = _score_node(node, search_terms)
        # 额外加权 material_tags 匹配
        mat_tags = node.get("material_tags", [])
        for mt in mat_tags:
            if mt.lower() in material_name.lower() or material_name.lower() in mt.lower():
                score += 5
        if score > 0:
            candidates.append((node, score))

    candidates.sort(key=lambda x: (-x[1], -_rank_by_risk(x[0])))

    seen = set()
    unique = []
    for n, _ in candidates:
        nid = n.get("id", "")
        if nid not in seen:
            seen.add(nid)
            unique.append(n)
        if len(unique) >= MAX_RECOMMENDATIONS:
            break

    return [_format_node(n) for n in unique]


def match_by_issue(issue_title: str) -> list[dict]:
    """
    问题知识推荐：根据问题标题匹配知识节点。

    优先匹配高风险节点，关键词匹配 keywords + question_tags + 标题。
    """
    _ensure_loaded()
    if not _rag_nodes:
        return []

    search_terms = _expand_terms(issue_title)

    candidates = []
    for node in _rag_nodes:
        score = _score_node(node, search_terms)
        if score > 0:
            candidates.append((node, score))

    # 先按匹配分数，再按风险等级
    candidates.sort(key=lambda x: (-x[1], -_rank_by_risk(x[0])))

    seen = set()
    unique = []
    for n, _ in candidates:
        nid = n.get("id", "")
        if nid not in seen:
            seen.add(nid)
            unique.append(n)
        if len(unique) >= MAX_RECOMMENDATIONS:
            break

    return [_format_node(n) for n in unique]


def match_by_knowledge_ids(knowledge_ids: list[str]) -> list[dict]:
    """
    根据 KN 编号列表直接查找知识节点（用于预设关联）。
    """
    _ensure_loaded()
    if not knowledge_ids or not _rag_nodes:
        return []

    id_set = set(knowledge_ids)
    results = []
    for node in _rag_nodes:
        if node.get("id", "") in id_set:
            results.append(node)
        if len(results) >= MAX_RECOMMENDATIONS:
            break

    return [_format_node(n) for n in results]


def get_knowledge_detail(kn_id: str) -> Optional[dict]:
    """
    获取单个知识节点的完整信息。
    从 rag_index.json 获取索引信息（不含详细正文）。
    """
    _ensure_loaded()
    for node in _rag_nodes:
        if node.get("id", "") == kn_id:
            return _format_node(node)
    return None


# ============ D8.12 装修决策辅助与经验沉淀 ============

def get_stage_tips(stage_name: str) -> dict:
    """
    D8.12: 获取阶段注意事项。

    复用 match_by_stage() 匹配知识节点，从 question_tags / title / keywords 中提取注意事项。
    返回：{stage: str, tips: [{tip, risk, source_title}]}
    """
    _ensure_loaded()

    # 复用已有的阶段知识匹配
    matched = match_by_stage(stage_name)

    tips = []
    seen_texts = set()

    for node in matched:
        title = node.get("title", "")
        risk = node.get("risk", "")
        q_tags = node.get("question_tags", [])

        # 从 question_tags 提取注意事项
        for tag in q_tags:
            tag_text = tag.strip()
            if not tag_text or tag_text in seen_texts:
                continue
            seen_texts.add(tag_text)
            tips.append({
                "tip": tag_text,
                "risk": risk,
                "source_title": title,
            })

        # 如果 question_tags 不足，用 title 补充
        if len(tips) < 3 and title and title not in seen_texts:
            seen_texts.add(title)
            tips.append({
                "tip": title,
                "risk": risk,
                "source_title": title,
            })

    return {
        "stage": stage_name,
        "tips": tips[:8],  # 最多8条注意事项
    }


def get_task_checklist(task_name: str, knowledge_ids: Optional[list[str]] = None) -> dict:
    """
    D8.12: 获取任务完成检查清单。

    复用 match_by_task() 匹配知识节点，从 question_tags 提取检查项。
    返回：{task: str, checklist: [{item, risk, source_title}]}
    """
    _ensure_loaded()

    matched = match_by_task(task_name, knowledge_ids)

    checklist = []
    seen_texts = set()

    for node in matched:
        title = node.get("title", "")
        risk = node.get("risk", "")
        q_tags = node.get("question_tags", [])

        for tag in q_tags:
            tag_text = tag.strip()
            if not tag_text or tag_text in seen_texts:
                continue
            seen_texts.add(tag_text)
            checklist.append({
                "item": tag_text,
                "risk": risk,
                "source_title": title,
            })

    # 如果 question_tags 不足，用 title 补充为检查项
    for node in matched:
        title = node.get("title", "")
        risk = node.get("risk", "")
        if len(checklist) >= 5:
            break
        if title and title not in seen_texts:
            seen_texts.add(title)
            checklist.append({
                "item": title,
                "risk": risk,
                "source_title": title,
            })

    return {
        "task": task_name,
        "checklist": checklist[:6],  # 最多6条检查项
    }


def get_material_decision(material_name: str) -> dict:
    """
    D8.12: 获取材料决策辅助信息。

    复用 match_by_material() 匹配知识节点，将匹配结果分离为：
    - buy_tips: 购买关注点（与"选购""价格""品牌""合同"相关的知识节点）
    - acceptance_tips: 验收关注点（与"验收""检查""安装""质量"相关的知识节点）

    返回：{buy_tips: [{tip, risk, source_title}], acceptance_tips: [{tip, risk, source_title}]}
    """
    _ensure_loaded()

    matched = match_by_material(material_name)

    # 购买关注点关键词
    buy_keywords = {"选购", "购买", "价格", "报价", "品牌", "预算", "费用", "成本", "合同", "供应商", "渠道", "对比"}
    # 验收关注点关键词
    acceptance_keywords = {"验收", "检查", "安装", "质量", "施工", "标准", "核对", "收货", "检测"}

    buy_tips = []
    acceptance_tips = []
    seen_texts = set()

    for node in matched:
        title = node.get("title", "")
        risk = node.get("risk", "")
        q_tags = node.get("question_tags", [])
        keywords = node.get("keywords", [])

        # 合并所有可搜索文本
        all_text = " ".join([title] + q_tags + keywords).lower()

        # 判断属于购买关注点还是验收关注点
        is_buy = any(kw in all_text for kw in buy_keywords)
        is_acceptance = any(kw in all_text for kw in acceptance_keywords)

        # 提取注意事项文本
        tip_texts = []
        for tag in q_tags:
            tag_text = tag.strip()
            if tag_text and tag_text not in seen_texts:
                tip_texts.append(tag_text)
                seen_texts.add(tag_text)

        # 如果 question_tags 为空，用 title 作为 tip
        if not tip_texts and title and title not in seen_texts:
            tip_texts.append(title)
            seen_texts.add(title)

        for tip_text in tip_texts:
            tip_item = {
                "tip": tip_text,
                "risk": risk,
                "source_title": title,
            }
            if is_buy:
                buy_tips.append(tip_item)
            elif is_acceptance:
                acceptance_tips.append(tip_item)
            else:
                # 未能明确分类的，同时加入两个列表
                buy_tips.append(tip_item)
                acceptance_tips.append(tip_item)

    return {
        "buy_tips": buy_tips[:5],
        "acceptance_tips": acceptance_tips[:5],
    }


# ============ D9.1 装修流程导航 — 下一阶段准备事项 ============

# 下一阶段准备事项规则表（阶段名 → 准备事项分类）
_STAGE_PREPARE_RULES = {
    "收房验房": {
        "material": ["确认收房所需资料（身份证、购房合同、缴费凭证）"],
        "acceptance": ["准备验房工具（空鼓锤、水平尺、手电筒、卷尺）"],
        "confirm": ["确认开发商交付标准", "预约验房时间"],
    },
    "设计规划": {
        "material": ["收集户型图、承重墙图", "准备量房工具（激光测距仪）"],
        "acceptance": ["确认设计方案包含水电点位图"],
        "confirm": ["确认装修风格与预算范围", "选择设计师或设计公司"],
    },
    "装修准备": {
        "material": ["准备装修合同模板", "确认主材采购清单"],
        "acceptance": ["确认水电改造方案已定稿"],
        "confirm": ["办理装修许可证/物业报批", "确定施工方", "确认开工日期"],
    },
    "拆改施工": {
        "material": ["确认拆除范围图纸", "准备施工保护材料（地膜、护角）"],
        "acceptance": ["确认承重墙不可拆除", "拆除后垃圾清运方案"],
        "confirm": ["通知物业施工时间", "确认邻居告知"],
    },
    "水电施工": {
        "material": ["确认线管、电线、水管、配件品牌型号", "准备开关插座面板清单"],
        "acceptance": ["水电完工后需打压测试、通电测试", "强弱电交叉包锡箔纸"],
        "confirm": ["确认全屋开关插座位置", "确认水管走向与口径", "预约水电验收时间"],
    },
    "防水施工": {
        "material": ["确认防水涂料品牌型号（如聚氨酯/JS）", "准备闭水试验堵料"],
        "acceptance": ["防水层干后做48小时闭水试验", "卫生间墙面防水至少1.8米"],
        "confirm": ["确认防水区域（卫生间、厨房、阳台）", "通知楼下邻居配合闭水试验"],
    },
    "泥瓦施工": {
        "material": ["确认瓷砖型号、规格、数量", "准备美缝剂、十字卡", "确认水泥砂浆配比"],
        "acceptance": ["检查空鼓率（不超过5%）", "地砖排水坡度正确", "瓷砖对缝整齐"],
        "confirm": ["预约瓦工进场时间", "确认瓷砖铺贴方案（排版图）"],
    },
    "木工施工": {
        "material": ["确认板材品牌、环保等级", "准备五金件（铰链、滑轨）"],
        "acceptance": ["吊顶平整无开裂", "柜体封边严密", "抽屉滑轨顺滑"],
        "confirm": ["确认吊顶方案与灯位", "确认柜体尺寸与位置"],
    },
    "油漆施工": {
        "material": ["确认乳胶漆/油漆品牌色号", "准备腻子、底漆、面漆", "确认砂纸规格"],
        "acceptance": ["墙面平整无色差", "阴阳角顺直", "漆膜均匀无流挂"],
        "confirm": ["确认墙面颜色方案", "预约油漆工进场时间"],
    },
    "安装阶段": {
        "material": ["确认橱柜、卫浴、灯具到货时间", "准备安装工具与配件"],
        "acceptance": ["橱柜门板对齐、铰链顺畅", "卫浴打胶密实无渗漏", "灯具安装牢固"],
        "confirm": ["协调各安装工种顺序", "确认安装验收标准"],
    },
    "家具家电": {
        "material": ["确认家具尺寸与进门宽度匹配", "确认家电型号与电源要求"],
        "acceptance": ["家电通电测试正常", "家具无划痕损坏"],
        "confirm": ["预约家电配送安装时间", "确认家具进场顺序"],
    },
    "开荒入住": {
        "material": ["准备开荒保洁工具/预约保洁公司", "准备甲醛检测仪或预约检测"],
        "acceptance": ["甲醛浓度达标（≤0.08mg/m³）", "全屋清洁无死角"],
        "confirm": ["确认通风时间是否充足", "预约保洁日期"],
    },
    "售后维护": {
        "material": ["整理保修卡、发票、合同", "建立维修联系通讯录"],
        "acceptance": ["确认各项目保修期限", "保留隐蔽工程照片"],
        "confirm": ["记录水电改造图纸存档", "确认物业维修联系方式"],
    },
}


def get_next_stage_prepare(stage_name: str) -> dict:
    """
    D9.1: 获取下一阶段准备事项。

    使用规则匹配（_STAGE_PREPARE_RULES），不使用AI，不增加复杂算法。
    返回：{stage: str, prepare_items: [{category, items: [str]}]}
    """
    rules = _STAGE_PREPARE_RULES.get(stage_name, {})

    prepare_items = []
    category_labels = {
        "material": "材料准备",
        "acceptance": "验收注意",
        "confirm": "提前确认事项",
    }
    for cat_key in ("material", "acceptance", "confirm"):
        items = rules.get(cat_key, [])
        if items:
            prepare_items.append({
                "category": category_labels[cat_key],
                "items": items,
            })

    return {
        "stage": stage_name,
        "prepare_items": prepare_items,
    }


# ============ D13.1 问题知识分析（按分类分组） ============

def get_issue_analysis(issue_title: str) -> dict:
    """
    D13.1: 问题知识分析 — 将 match_by_issue 结果按 category 自然分组。

    与 match_by_issue 不同，本函数返回分组结构，便于前端按卡片展示：
    - categories: [{category, nodes: [{id, title, risk, question_tags}]}]
    - total: 匹配到的知识节点总数

    分组逻辑：按知识节点的 category 字段自然分组，不硬编码分类名。
    """
    matched = match_by_issue(issue_title)
    if not matched:
        return {"categories": [], "total": 0}

    # 按 category 分组
    from collections import OrderedDict
    groups = OrderedDict()
    for node in matched:
        cat = node.get("category", "其他")
        if cat not in groups:
            groups[cat] = []
        groups[cat].append(node)

    categories = []
    for cat, nodes in groups.items():
        categories.append({
            "category": cat,
            "nodes": nodes,
        })

    return {
        "categories": categories,
        "total": len(matched),
    }


# ============ D13(新) 装修智能助手 ============ #

def get_stage_alerts(stage_name: str) -> dict:
    """
    D13.1: 获取当前阶段的高风险知识提醒。
    D13.7.2 增强：每条 alert 增加 reason 字段，说明推荐原因。

    复用 match_by_stage()，筛选 risk="高" 的节点。
    高风险不足3条时补充中风险。
    返回：{stage_name, alerts: [{id, title, risk, category, question_tags, reason}], total}
    """
    matched = match_by_stage(stage_name)
    if not matched:
        return {"stage_name": stage_name, "alerts": [], "total": 0}

    high = [n for n in matched if "高" in n.get("risk", "")]
    medium = [n for n in matched if "中" in n.get("risk", "")]

    alerts = high[:]
    if len(alerts) < 3:
        alerts.extend(medium[:3 - len(alerts)])

    # D13.7.2: 为每条 alert 添加推荐原因
    for a in alerts:
        reasons = []
        if "高" in a.get("risk", ""):
            reasons.append("高风险事项")
        elif "中" in a.get("risk", ""):
            reasons.append("中风险事项")
        reasons.append(f"当前阶段「{stage_name}」重点知识")
        a["reason"] = "、".join(reasons)

    return {
        "stage_name": stage_name,
        "alerts": alerts[:5],
        "total": len(alerts),
    }


def _format_node_full(node: dict) -> dict:
    """格式化输出完整节点（含 keywords/material_tags/construction_tags + 正文内容）"""
    base = {
        **_format_node(node),
        "keywords": node.get("keywords", []),
        "material_tags": node.get("material_tags", []),
        "construction_tags": node.get("construction_tags", []),
    }

    # D14.1: 合并 knowledge_nodes.json 的完整正文字段
    kn_id = node.get("id", "")
    full_node = _kn_nodes.get(kn_id)
    if full_node:
        base["content"] = full_node.get("知识说明", "")
        base["recommended_practice"] = full_node.get("推荐做法", "")
        base["wrong_practice"] = full_node.get("错误做法", "")
        base["common_pitfalls"] = full_node.get("常见坑", "")
        base["industry_standard"] = full_node.get("行业标准", "")
        base["risk_explanation"] = full_node.get("风险说明", "")
        base["inspection_method"] = full_node.get("验收方法", "")
        base["real_case"] = full_node.get("真实案例", "")
        base["budget_impact"] = full_node.get("预算影响", "")
        base["user_question"] = full_node.get("用户问题", "")
        base["applicable_time"] = full_node.get("适用时间", "")
        base["source"] = full_node.get("来源", "")

    return base


def get_knowledge_detail_full(kn_id: str) -> Optional[dict]:
    """
    D13.4 + D14.1: 获取知识节点完整信息。
    返回基础字段 + keywords/material_tags/construction_tags + 正文内容字段。
    """
    _ensure_loaded()
    for node in _rag_nodes:
        if node.get("id", "") == kn_id:
            return _format_node_full(node)
    return None


def search_knowledge(query: str, stage: str = "", risk: str = "",
                     page: int = 1, page_size: int = 20) -> dict:
    """
    D13.5: 知识库搜索。

    搜索范围：title + keywords + question_tags
    筛选：stage（精确匹配）、risk（包含匹配）
    排序：匹配分数降序 → 风险等级降序
    分页：page/page_size
    """
    _ensure_loaded()
    if not _rag_nodes or not query.strip():
        return {"total": 0, "page": page, "page_size": page_size, "items": []}

    search_terms = _expand_terms(query)
    scored = []
    for node in _rag_nodes:
        # 筛选条件
        if stage and node.get("stage", "") != stage:
            continue
        if risk and risk not in node.get("risk", ""):
            continue
        # 匹配打分
        score = _score_node(node, search_terms)
        if score > 0:
            scored.append((node, score))

    scored.sort(key=lambda x: (-x[1], -_rank_by_risk(x[0])))

    total = len(scored)
    start = (page - 1) * page_size
    end = start + page_size
    items = []
    for n, s in scored[start:end]:
        item = _format_node(n)
        item["_score"] = s
        items.append(item)

    return {"total": total, "page": page, "page_size": page_size, "items": items}


# ============ D13.7 知识智能推荐增强 ============ #

def recommend_knowledge_for_task(
    task_name: str,
    stage_name: str = "",
    material_names: Optional[list[str]] = None,
    knowledge_ids: Optional[list[str]] = None,
) -> list[dict]:
    """
    D13.7.1: 任务上下文知识推荐（多维匹配 + 推荐原因）。

    合并 match_by_task + match_by_stage + match_by_material 三维度匹配结果，
    加权排序，每条结果附带 reason 字段说明推荐理由。

    权重设计：
    - 模板预设关联: +12（最高优先级）
    - 任务名称匹配: +10
    - 当前阶段关联: +5
    - 涉及材料相关: +3 per material
    - 风险等级加权: 高+6 / 中+4 / 低+2

    返回最多 MAX_RECOMMENDATIONS 条，每条含基础字段 + reason 字段。
    """
    _ensure_loaded()
    if not _rag_nodes:
        return []

    # 1. 收集各维度匹配结果
    task_results = match_by_task(task_name, knowledge_ids) if task_name else []
    stage_results = match_by_stage(stage_name) if stage_name else []

    material_results_map: dict[str, list[str]] = {}  # node_id → [material_names]
    if material_names:
        for mname in material_names:
            for n in match_by_material(mname):
                nid = n["id"]
                if nid not in material_results_map:
                    material_results_map[nid] = []
                if mname not in material_results_map[nid]:
                    material_results_map[nid].append(mname)

    # 2. 合并加权
    node_scores: dict[str, dict] = {}  # id → {node, score, reasons: list}

    preset_id_set = set(knowledge_ids or [])

    for n in task_results:
        nid = n["id"]
        if nid not in node_scores:
            node_scores[nid] = {"node": dict(n), "score": 0, "reasons": []}
        if nid in preset_id_set:
            node_scores[nid]["score"] += 12
            node_scores[nid]["reasons"].append("模板预设关联")
        else:
            node_scores[nid]["score"] += 10
            node_scores[nid]["reasons"].append("任务名称匹配")

    for n in stage_results:
        nid = n["id"]
        if nid not in node_scores:
            node_scores[nid] = {"node": dict(n), "score": 0, "reasons": []}
        node_scores[nid]["score"] += 5
        node_scores[nid]["reasons"].append(f"当前阶段（{stage_name}）关联")

    for nid, mnames in material_results_map.items():
        # 需要从 stage_results 或 task_results 中找到节点信息
        # 如果节点不在 node_scores 中，尝试从 _rag_nodes 查找
        if nid not in node_scores:
            for n in _rag_nodes:
                if n.get("id", "") == nid:
                    node_scores[nid] = {"node": _format_node(n), "score": 0, "reasons": []}
                    break
        if nid in node_scores:
            node_scores[nid]["score"] += 3
            mlabel = "、".join(mnames)
            node_scores[nid]["reasons"].append(f"涉及材料「{mlabel}」相关")

    # 3. 风险等级加权
    for info in node_scores.values():
        risk_rank = _rank_by_risk(info["node"])
        info["score"] += risk_rank * 2

    # 4. 排序
    sorted_items = sorted(node_scores.values(), key=lambda x: -x["score"])

    # 5. 构建结果（含 reason 字段）
    result = []
    for info in sorted_items[:MAX_RECOMMENDATIONS]:
        node = info["node"]
        node["reason"] = "、".join(info["reasons"])
        result.append(node)

    return result
