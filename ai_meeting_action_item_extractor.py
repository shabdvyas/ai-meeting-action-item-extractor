# AI Meeting Action Item Extractor - pure stdlib demo
import re
from collections import Counter, defaultdict
from dataclasses import dataclass, field
ACTION_VERBS=["send","prepare","review","fix","create","update","schedule","share","complete","deliver","check","write","design","test","deploy"]
URGENCY={"urgent":3,"asap":3,"immediately":3,"critical":3,"important":2,"soon":1,"priority":2}
DEADLINE_RE=re.compile(r"\b(today|tomorrow|monday|tuesday|wednesday|thursday|friday|next week|by \w+ \d{1,2}|in \d+ days?)\b",re.I)
OWNER_RE=re.compile(r"^([A-Z][a-z]+)(?:\s*[:,-]|\s+will|\s+should|\s+needs to)")
@dataclass
class ActionItem:
    owner:str; task:str; deadline:str="unspecified"; priority:int=1; source:str=""
    def label(self):
        return {1:"LOW",2:"MEDIUM",3:"HIGH",4:"CRITICAL"}.get(min(self.priority,4),"LOW")
    def line(self):
        return f"[{self.label()}] {self.owner}: {self.task} (due: {self.deadline})"
@dataclass
class MeetingExtractor:
    items:list=field(default_factory=list)
    def priority_for(self,text):
        low=text.lower(); score=1
        for word,weight in URGENCY.items():
            if word in low: score=max(score,weight)
        if "today" in low or "tomorrow" in low: score=max(score,3)
        return score
    def clean_task(self,text,owner):
        task=re.sub(rf"^{owner}\s*[:,-]?\s*","",text.strip(" ."))
        task=re.sub(r"^(will|should|needs to|please|action item:?)\s+","",task,flags=re.I)
        return task[0].upper()+task[1:] if task else task
    def parse_line(self,line):
        low=line.lower()
        if not any(re.search(rf"\b{v}\b",low) for v in ACTION_VERBS): return None
        if "?" in line and "will" not in low: return None
        m=OWNER_RE.search(line.strip()); owner=m.group(1) if m else "Unassigned"
        m2=re.search(r"(?:assign(?:ed)? to|owner:?)\s+([A-Z][a-z]+)",line)
        if m2: owner=m2.group(1)
        d=DEADLINE_RE.search(line)
        deadline=d.group(1).lower() if d else "unspecified"
        return ActionItem(owner,self.clean_task(line,owner),deadline,self.priority_for(line),line)
    def extract(self,transcript):
        seen=set(); self.items=[]
        for raw in transcript:
            for sentence in re.split(r"(?<=[.!])\s+",raw.strip()):
                item=self.parse_line(sentence)
                if not item: continue
                key=(item.owner.lower(),re.sub(r"\W+"," ",item.task.lower()).strip())
                if key in seen: continue
                seen.add(key); self.items.append(item)
        self.items.sort(key=lambda x:(-x.priority,x.owner,x.task))
        return self.items
    def report(self):
        print("=== AI Meeting Action Items ===")
        grouped=defaultdict(list)
        for item in self.items: grouped[item.owner].append(item)
        for owner in sorted(grouped):
            print(f"\nOwner: {owner}")
            for item in grouped[owner]: print(" -",item.line())
        by_owner=Counter(i.owner for i in self.items)
        by_priority=Counter(i.label() for i in self.items)
        dated=sum(1 for i in self.items if i.deadline!="unspecified")
        print(f"\nTotal actions: {len(self.items)} | With deadline: {dated}")
        print("By priority:",dict(by_priority))
        busiest=by_owner.most_common(1)[0] if by_owner else ("none",0)
        print(f"Busiest owner: {busiest[0]} ({busiest[1]} tasks)")
        print(f"Deadline coverage: {dated/len(self.items)*100:.0f}%")
def demo_transcript():
    return ["Shabd will prepare the client demo by Friday, this is important.",
        "Ritik needs to fix the login bug today, it is urgent.",
        "Priya should review the pricing page tomorrow.",
        "We discussed the new logo colours for a while.",
        "Aman will schedule the vendor call next week.",
        "Shabd will prepare the client demo by Friday, this is important.",
        "Assign to Priya: send the invoice summary in 2 days.",
        "Ritik should test the payment flow by Monday.",
        "Neha will write the release notes soon.",
        "Can someone check the analytics?",
        "Aman needs to deploy the hotfix immediately, critical issue."]
def main():
    extractor=MeetingExtractor(); items=extractor.extract(demo_transcript())
    extractor.report()
    print("\nNext follow-up: message owners of HIGH/CRITICAL items first.")
    assert len(items)>=7 and any(i.priority>=3 for i in items)
if __name__=="__main__":
    main()
