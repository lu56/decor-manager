import sys, json, os
sys.path.insert(0, os.path.join(os.getcwd(), "backend"))
os.chdir(os.path.join(os.getcwd(), "backend"))
from services.knowledge_service import match_by_issue, match_by_stage, match_by_task, match_by_material

# Test match_by_issue with real renovation keywords
result = match_by_issue("墙面开裂")
print(f"match_by_issue('墙面开裂'): {len(result)} results")
if result:
    print(f"  [0] title={result[0].get('title','')}, risk={result[0].get('risk','')}")
    
result2 = match_by_issue("防水渗漏")
print(f"match_by_issue('防水渗漏'): {len(result2)} results")
if result2:
    print(f"  [0] title={result2[0].get('title','')}, risk={result2[0].get('risk','')}")

result3 = match_by_issue("C54-in_rework测试")
print(f"match_by_issue('C54-in_rework测试'): {len(result3)} results (expected 0)")
