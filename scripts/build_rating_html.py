"""Build a self-contained rating page (no network, no key) from experiments/human_reply_pack/items.csv. Open rate.html in Chrome."""
import csv, json
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
D = ROOT / "experiments/human_reply_pack"
rows = list(csv.DictReader(open(D / "items.csv", encoding="utf-8")))
items = [{"id": r["item_id"], "request": r["request"], "goal": r["your_hidden_goal"], "question": r["question_asked"],
          "options": [o.split(": ", 1)[1] if ": " in o else o for o in r["options"].split(" | ")]} for r in rows]
HTML = r"""<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><title>Reply rating</title>
<style>
body{font:16px/1.5 system-ui,Arial,sans-serif;max-width:760px;margin:24px auto;padding:0 16px;color:#222}
.card{border:1px solid #ccc;border-radius:10px;padding:18px;margin:14px 0;background:#fafafa}
.lbl{font-size:12px;text-transform:uppercase;letter-spacing:.06em;color:#666;margin-top:10px}
.txt{font-size:17px}.goal{background:#eef6ff;padding:8px 10px;border-radius:6px}
label.opt{display:block;padding:8px 10px;margin:6px 0;border:1px solid #ccc;border-radius:8px;cursor:pointer;background:#fff}
label.opt:hover{background:#f0f0f0}input:checked+span{font-weight:700}
button{font:inherit;padding:8px 14px;border-radius:8px;border:1px solid #888;background:#fff;cursor:pointer}
button.p{background:#2a6df4;color:#fff;border-color:#2a6df4}
#bar{height:8px;background:#ddd;border-radius:4px}#fill{height:8px;background:#2a6df4;border-radius:4px;width:0}
.row{display:flex;gap:10px;align-items:center;flex-wrap:wrap}.small{font-size:13px;color:#555}
</style></head><body>
<h2>Answer as the user</h2>
<div id="start" class="card">
<p>For each item, imagine you are the user who sent the <b>request</b> and whose real <b>goal</b> is shown in blue. An assistant asks you a question. Click the option you would honestly pick, as quickly and naturally as you can (about 20 seconds). If you would not know or nothing fits, still pick the closest option and tick "unsure". Do not look anything up, and do not discuss items with the other rater.</p>
<p>Your name or initials (used in the file name): <input id="name" size="14"> <button class="p" onclick="begin()">Start</button></p>
<p class="small">Progress saves in this browser automatically, so you can close the tab and resume (same browser, same file). When finished, click "Download my answers" and send me the file.</p>
</div>
<div id="main" style="display:none">
<div id="bar"><div id="fill"></div></div><p class="small" id="count"></p>
<div class="card">
<div class="lbl">User request</div><div class="txt" id="req"></div>
<div class="lbl">Your real goal</div><div class="txt goal" id="goal"></div>
<div class="lbl">The assistant asks</div><div class="txt" id="q"></div>
<div class="lbl">Your answer</div><div id="opts"></div>
<label class="small"><input type="checkbox" id="unsure"> unsure / nothing fits well</label>
</div>
<div class="row"><button onclick="go(-1)">Back</button><button class="p" onclick="go(1)">Next</button>
<button onclick="dl()">Download my answers</button><span class="small" id="msg"></span></div>
<p class="small">Keyboard: press 1, 2, 3... to choose an option, then Enter for Next.</p>
</div>
<script>
const ITEMS=__ITEMS__;let ans={},i=0,who="";
const KEY=()=>"reply_rating_"+who;
function begin(){who=document.getElementById("name").value.trim().replace(/[^A-Za-z0-9_-]/g,"");if(!who){alert("Please enter your name or initials");return}
 try{ans=JSON.parse(localStorage.getItem(KEY())||"{}")}catch(e){ans={}}
 document.getElementById("msg").textContent="";
 i=0;while(i<ITEMS.length-1&&ans[ITEMS[i].id]!==undefined)i++;
 document.getElementById("start").style.display="none";document.getElementById("main").style.display="block";show()}
function show(){const it=ITEMS[i],a=ans[it.id]||{};
 document.getElementById("req").textContent=it.request;document.getElementById("goal").textContent=it.goal;document.getElementById("q").textContent=it.question;
 const o=document.getElementById("opts");o.innerHTML="";
 it.options.forEach((t,k)=>{const l=document.createElement("label");l.className="opt";
  l.innerHTML='<input type="radio" name="r" value="'+k+'"'+(a.reply===k?" checked":"")+'> <span></span>';l.querySelector("span").textContent=(k+1)+". "+t;
  l.querySelector("input").onchange=()=>save();o.appendChild(l)});
 document.getElementById("unsure").checked=!!a.unsure;document.getElementById("unsure").onchange=()=>save();
 const n=Object.keys(ans).length;document.getElementById("count").textContent="Item "+(i+1)+" of "+ITEMS.length+"  |  answered "+n;
 document.getElementById("fill").style.width=(100*n/ITEMS.length)+"%"}
function save(){const it=ITEMS[i],c=document.querySelector('input[name="r"]:checked');if(!c)return;
 ans[it.id]={reply:+c.value,unsure:document.getElementById("unsure").checked?1:0,t:Date.now()};try{localStorage.setItem(KEY(),JSON.stringify(ans))}catch(e){}show()}
function go(d){if(d>0&&ans[ITEMS[i].id]===undefined){document.getElementById("msg").textContent="Pick an option first";return}
 document.getElementById("msg").textContent="";i=Math.min(ITEMS.length-1,Math.max(0,i+d));show()}
function dl(){const miss=ITEMS.filter(x=>ans[x.id]===undefined).length;if(miss&&!confirm(miss+" items unanswered. Download anyway?"))return;
 let s="item_id,rater,reply_number,unsure\n";ITEMS.forEach(x=>{const a=ans[x.id];if(a)s+=x.id+","+who+","+a.reply+","+a.unsure+"\n"});
 const b=new Blob([s],{type:"text/csv"}),u=URL.createObjectURL(b),e=document.createElement("a");e.href=u;e.download="ratings_"+who+".csv";e.click()}
document.addEventListener("keydown",e=>{if(document.getElementById("main").style.display!=="block"||e.target.tagName==="INPUT"&&e.target.type==="text")return;
 const k=parseInt(e.key);if(k>=1&&k<=ITEMS[i].options.length){document.querySelectorAll('input[name="r"]')[k-1].checked=true;save()}
 else if(e.key==="Enter")go(1)});
</script></body></html>"""
(D / "rate.html").write_text(HTML.replace("__ITEMS__", json.dumps(items, ensure_ascii=False)), encoding="utf-8")
print(len(items), "items ->", D / "rate.html")
