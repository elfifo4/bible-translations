"""Hash-bound source-specific corrections, never fabricate missing Hebrew text."""
from build import digest

def segments(text, cuts, targets, join=False):
    if not targets:
        if cuts or join: raise ValueError("invalid source-only rule")
        return []
    if len(cuts)+1!=len(targets) or cuts!=sorted(set(cuts)):
        raise ValueError("invalid split count or order")
    if any(type(i)!=int or i<=0 or i>=len(text)-1 or text[i]!=" " for i in cuts):
        raise ValueError("split not at source word boundary")
    start=0; result=[]
    for end,target in zip(cuts+[len(text)],targets):
        piece=text[start:end]
        if not piece or piece!=piece.strip(): raise ValueError("empty or malformed piece")
        result.append({"target":target,"text":piece,"join":join})
        start=end+1
    if " ".join(x["text"] for x in result)!=text: raise ValueError("source reconstruction mismatch")
    return result

def expand_rules(rows,titles,review,source_sha):
    if review["sourceSha256"]!=source_sha: raise ValueError("Portuguese rule source drift")
    result={}; lookup={v["sourceRef"]:v["text"] for v in rows}
    for key,rule in review["rules"].items():
        text=lookup[key]
        if digest(text.encode("utf-8"))!=rule["sha256"]: raise ValueError("source row drift "+key)
        entry={"sourceText":text,"reason":rule["reason"],"segments":segments(text,rule.get("splitAt",[]),rule["targets"],rule.get("join",False))}
        if "titleSha256" in rule:
            title=titles[key]
            if digest(title.encode("utf-8"))!=rule["titleSha256"]: raise ValueError("heading drift "+key)
            entry["titleSegments"]=segments(title,rule["titleSplitAt"],rule["titleTargets"])
        result[key]=entry
    return result
