"use strict";
const $ = id => document.getElementById(id);
const all = selector => [...document.querySelectorAll(selector)];
const text = (tag, content) => Object.assign(document.createElement(tag), {textContent:content});
const icons = {
  library:"M3 4h4v16H3z M10 4h3v16h-3z M16 5l3-1 4 15-3 1z",
  sliders:"M3 7h3m4 0h11M3 17h11m4 0h3 M6 5h4v4H6zM14 15h4v4h-4z",
  mic:"M9 5a3 3 0 0 1 6 0v7a3 3 0 0 1-6 0z M5 10v2a7 7 0 0 0 14 0v-2M12 19v3",
  grid:"M4 4h6v6H4zM14 4h6v6h-6zM4 14h6v6H4zM14 14h6v6h-6z",
  play:"M6 4l13 8-13 8z", board:"M3 5h18v14H3zM9 5v14m6-14v14",
  expand:"M4 9V4h5m6 0h5v5M4 15v5h5m6 0h5v-5", close:"M5 5l14 14M5 19L19 5",
  file:"M5 3h10l4 4v14H5zM9 12h6m-6 4h6", download:"M5 16v4h14v-4M12 3v12m-5-5 5 5 5-5"
};
all("[data-icon]").forEach(el=>{
  const name=el.dataset.icon;
  el.innerHTML='<svg aria-hidden="true" viewBox="0 0 24 24" fill="'+(name==="play"?"currentColor":"none")+'" stroke="currentColor" stroke-width="1.65" stroke-linecap="round" stroke-linejoin="round"><path d="'+icons[name]+'"/></svg>';
});

const titles = {
  auto:"Automatic", miniature:"Miniature", cartoon:"Cartoon", clay:"Clay", blueprint:"Blueprint",
  xray:"X-ray", espeak:"eSpeak", edge:"Edge TTS", openai:"OpenAI", elevenlabs:"ElevenLabs",
  kokoro:"Kokoro",omnivoice:"OmniVoice", ink:"Ink", local:"Local templates",
  draft:"Draft", preview:"Preview", full:"Full HD", "4k":"4K", whisper:"Whisper",
  en:"English", hi:"Hindi", "hi-Latn":"Hinglish",ur:"Urdu",fr:"French",de:"German",es:"Spanish",
  pt:"Portuguese",ar:"Arabic",ja:"Japanese",zh:"Chinese",tr:"Turkish",it:"Italian",ru:"Russian"
};
const descriptions = {
  miniature:"A tiny world with warm light and fine details.",
  cartoon:"Bright colors and animated forms.",
  ink:"A graphic finish with dark contours.",
  isometric:"A model seen from above.",
  blueprint:"Technical lines on a blue ground.",
  clay:"Soft materials and rounded forms.",
  voxel:"Block-built silhouettes.",
  nature:"Organic tones and open-air light.",
  cinematic:"Dramatic contrast and film color.",
  xray:"Luminous forms on a deep backdrop.",
  engineering:"A clean view of moving parts.",
  realistic:"Natural color and material shading."
};
const imageFor = name => "/static/styles/"+name+".jpg";
const fullImage = name => imageFor(name+".wide");
const cap = s => titles[s] || (s[0].toUpperCase()+s.slice(1));
let opts, style="miniature", shape="9:16", mode="topic", current=null, timer, messageTimer, board;
let drafts={topic:$("content").value,script:""};
const states={ready:"Ready",failed:"Failed",cancelled:"Cancelled",interrupted:"Interrupted",queued:"Queued",running:"Working",stopping:"Stopping"};
const isRunning=job=>["queued","running","stopping"].includes(job.state);
const remote=options=>options.planner!=="local" || ["edge","openai","elevenlabs"].includes(options.tts);
function error(err){
  $("message").textContent=err.message||String(err);
  $("message").hidden=false;
  clearTimeout(messageTimer);
  messageTimer=setTimeout(()=>$("message").hidden=true,6500);
}
async function api(path, body){
  const cfg={headers:{"x-astra":"studio"}};
  if(body!==undefined){
    cfg.method="POST";
    if(body instanceof FormData)cfg.body=body;
    else {cfg.headers["Content-Type"]="application/json";cfg.body=JSON.stringify(body)}
  }
  const res=await fetch("/api/"+path,cfg);
  const data=await res.json();
  if(!res.ok)throw Error(data.detail||"Request failed");
  return data;
}
function fill(el,list){
  el.replaceChildren(...list.map(k=>new Option(el.id==="fps"?k+" fps":cap(k),k)));
}
function openPane(name,title){
  $("panelName").textContent=title;
  all("#drawer>section").forEach(el=>el.hidden=el.id!==name);
  $("drawer").showModal();
  $("drawer").scrollTop=0;
}
$("dismiss").onclick=$("save").onclick=()=>$("drawer").close();
$("drawer").onclose=()=>$("listen").pause();
$("openSettings").onclick=()=>openPane("settings","Voice & audio");
$("openGallery").onclick=()=>openPane("gallery","Choose a visual style");
$("expand").onclick=()=>{
  const img=$("large").querySelector("img");
  img.src=fullImage(style);img.alt=cap(style);
  $("large").showModal();
};
$("shrink").onclick=()=>$("large").close();
for(const dialog of all("dialog")){
  dialog.onclick=e=>{
    const r=dialog.getBoundingClientRect();
    if(e.clientX<r.left||e.clientX>r.right||e.clientY<r.top||e.clientY>r.bottom)dialog.close();
  };
}
function choose(name){
  style=name;
  $("sample").src=fullImage(name);$("sample").alt=cap(name)+" render sample";
  $("stage").style.setProperty("--image","url("+fullImage(name)+")");
  $("styleName").textContent=cap(name);$("styleDesc").textContent=descriptions[name];
  const shortlist=opts.style.slice(0,6);
  if(!shortlist.includes(name))shortlist[5]=name;
  for(const [id,list] of [["styles",shortlist],["gallery",opts.style]]){
    $(id).replaceChildren(...list.map(key=>{
      const button=document.createElement("button"), img=new Image();
      img.src=imageFor(key); img.alt="";
      button.className="tile";button.setAttribute("aria-pressed",key===name);
      button.append(img,cap(key));
      button.onclick=()=>{$("drawer").close(); exitJob();choose(key)};
      return button;
    }));
  }
}
function syncForm(){
  const audio=mode==="audio";
  $("audioBox").hidden=!audio;$("content").hidden=audio||mode==="transcript";
  $("textBox").hidden=mode!=="transcript"&&(!audio||!$("transcript").files.length);
  $("textBox").querySelector("small").textContent=audio?"Optional SRT, VTT, JSON or TXT":"SRT, VTT, JSON or TXT";
  $("voiceLabel").hidden=audio;$("modelLabel").hidden=!audio;
  $("advancedModel").hidden=audio;
  $(audio?"modelLabel":"advancedModel").append($("model"));
  $("voice").disabled=audio;
  $("content").maxLength=mode==="script"?120000:1800;
  $("content").setAttribute("aria-label",cap(mode));
  $("content").placeholder=mode==="script"?"Paste the words you want narrated":"What would you like to explain?";
  $("hint").textContent={
    topic:$("planner").value==="local"?"Local topics use one of six world scripts. For custom stories, paste a script or change the planner.":"Your planner writes a script and times the camera moves.",
    script:"The narrator reads your script. Change the voice in Settings.",
    audio:"Whisper times the words in the recording. ",
    transcript:"Include timestamps to use your own timing. Choose Silent to skip narration."
  }[mode];
  $("layoutLabel").hidden=$("world").value!=="custom";
  if($("world").value==="custom" && $("planner").value==="local")
    $("hint").textContent="Use a script or recording with a scene file like examples/wind.json. For a topic choose an AI planner.";
  if(audio){
    const toggle=text("button",$("transcript").files.length?"Remove transcript":"+ Add transcript");
    toggle.type="button";
    toggle.onclick=()=>{
      if($("transcript").files.length){
        $("transcript").value="";
        $("textBox").querySelector("strong").textContent="Choose a transcript";
        syncForm();
      }else $("transcript").click();
    };
    $("hint").append(toggle);
  }
  $("consent").hidden=!remote({planner:$("planner").value,tts:audio?"auto":$("tts").value});
}
for(const btn of all("[data-mode]")){
  btn.onclick=()=>{
    if(mode in drafts)drafts[mode]=$("content").value;
    mode=btn.dataset.mode;
    all("[data-mode]").forEach(b=>b.setAttribute("aria-pressed",b===btn));
    $("content").value=drafts[mode]||"";
    $("remote").checked=false;
    syncForm();
  };
}
all("[data-shape]").forEach(btn=>btn.onclick=()=>{
  shape=btn.dataset.shape;
  all("[data-shape]").forEach(b=>b.setAttribute("aria-pressed",btn===b));
});
for(const id of ["audio","transcript"]){
  $(id).onchange=()=>{
    $(id).parentElement.querySelector("strong").textContent=$(id).files[0]?.name||"Choose file";
    syncForm();
  };
}
$("tts").onchange=$("world").onchange=$("planner").onchange=()=>{$("remote").checked=false;syncForm()};
$("film").onsubmit=async e=>{
  e.preventDefault();
  const data=new FormData();
  const source=mode==="audio"||mode==="transcript"?$(mode).files[0]:$("content").value.trim();
  if(!source)return error("Add a "+mode+" first.");
  data.set(mode,source);
  if($("world").value==="custom" && $("assets").files.length)data.set("assets",$("assets").files[0]);
  if(mode==="audio"&&$("transcript").files.length)data.set("transcript",$("transcript").files[0]);
  for(const key of ["world","planner","language","align","quality","fps","model","tts","voice"]){
    if(mode!=="audio"||!["tts","voice"].includes(key))data.set(key,$(key).value);
  }
  data.set("style",style);data.set("aspect",shape);
  if(!$("captions").checked)data.set("no-captions","yes");
  if(!$("sfx").checked)data.set("no-sfx","yes");
  if($("music").checked)data.set("music","yes");
  if(e.submitter===$("plan"))data.set("plan-only","yes");
  if(!$("consent").hidden){
    if(!$("remote").checked)return error("Please confirm use of external services.");
    data.set("remote","yes");
  }
  $("make").disabled=$("plan").disabled=true;
  try{show(await api("jobs",data))}
  catch(err){error(err)}
  finally{$("make").disabled=$("plan").disabled=false}
};
function exitJob(){
  clearTimeout(timer);current=null;
  $("player").pause();$("player").removeAttribute("src");$("player").load();
  $("preview").hidden=false;$("result").hidden=true;
}
$("back").onclick=exitJob;
const path=(id)=>"jobs/"+id;
const file=(id,name)=>"/api/"+path(id)+"/files/"+name;
function show(job){
  exitJob();current=job;
  $("drawer").close();
  $("preview").hidden=true;$("result").hidden=false;
  $("player").hidden=true;$("status").hidden=false;
  $("filmName").textContent=job.title;
  $("phase").textContent=states[job.state];$("detail").textContent="";
  $("progress").hidden=true;
  for(const id of ["edit","stop","retry","download"])$(id).hidden=true;
  $("extra").replaceChildren();
  if(innerWidth<760)$("result").scrollIntoView({behavior:"smooth"});
  historyList().catch(error);
  poll(job.id);
}
async function poll(id){
  try{
    const job=await api(path(id));
    if(current?.id!==id)return;
    current=job;
    const active=isRunning(job), done=job.state==="ready", log=job.log||"";
    const movie=done&&job.files.includes("video.mp4");
    $("player").hidden=!movie;$("status").hidden=movie;
    $("download").hidden=!movie;$("stop").hidden=!["queued","running"].includes(job.state);
    $("edit").hidden=active||!job.editable;$("retry").hidden=active||done;
    $("console").textContent=log||job.error||"Waiting for output.";
    $("logs").textContent=active?"Live log":"Log";
    if(movie){
      $("player").src=$("download").href=file(id,"video.mp4");
      $("download").download="astra-"+id.slice(0,8)+".mp4";
    }
    const match=Array.from(log.matchAll(/Frame\s+(\d+)\s*\/\s*(\d+)/ig)).pop();
    let state=states[job.state];
    if(active&&match)state="Rendering · "+Math.floor(100*match[1]/match[2])+"%";
    if(done&&!movie)state="Storyboard ready";
    $("phase").textContent=state;
    $("detail").textContent=done?"Review the shots, then render your film.":job.error||log.trim().split("\n").pop()||"Preparing the workspace…";
    $("progress").hidden=!active;
    document.querySelector(".loading").classList.toggle("busy",active);
    if(match)$("progress").value=100*match[1]/match[2];else $("progress").removeAttribute("value");
    if(active)timer=setTimeout(()=>poll(id),1350);
    else $("extra").replaceChildren(...job.files.filter(n=>n!=="video.mp4").map(name=>{
      const a=text("a",{"board.json":"Shot list","report.json":"Report","sheet.jpg":"Contact sheet","words.json":"Word timings","voice.wav":"Voice track","captions.srt":"Subtitles","script.txt":"Script","mix.wav":"Final mix"}[name]||name);
      a.href=file(id,name);a.download=name;return a;
    }));
  }catch(err){
    if(current?.id===id){$("detail").textContent="Reconnecting… "+err.message;timer=setTimeout(()=>poll(id),4000)}
  }
}
$("logs").onclick=()=>openPane("log","Render log");
$("stop").onclick=async()=>{
  try{
    const id=current.id;
    await api(path(id)+"/stop",{});
    if(current?.id===id){clearTimeout(timer);poll(id)}
  }catch(err){error(err)}
};
$("retry").onclick=async()=>{
  const external=current.action==="make"&&remote(current.options);
  if(external&&!confirm("Retry with external services? Charges may apply."))return;
  try{show(await api(path(current.id)+"/retry",{remote:external}))}catch(err){error(err)}
};
async function historyList(){
  const jobs=await api("jobs");
  $("jobCount").textContent=jobs.length;$("jobCount").hidden=!jobs.length;
  if(!jobs.length){$("history").replaceChildren(text("p","Your plans and renders will appear here."));return}
  $("history").replaceChildren(...jobs.map(job=>{
    const btn=document.createElement("button"), img=new Image(), group=document.createElement("div");
    img.src=imageFor(job.options.style);img.alt="";
    btn.className="entry";
    const desc=[states[job.state], cap(job.options.style),new Date(job.created*1000).toLocaleString()].join(" · ");
    group.append(text("strong",job.title),text("small",desc));
    btn.append(img,group);btn.onclick=()=>show(job);return btn;
  }));
}
$("openJobs").onclick=async()=>{
  try{await historyList();openPane("history","Library")}catch(err){error(err)}
};
function drawShots(){
  $("shots").replaceChildren(...board.shots.map((shot,i)=>{
    const row=document.createElement("div"), controls=document.createElement("div");
    const cue=text("button","▶  "+shot.start.toFixed(2)+" – "+shot.end.toFixed(2)+" s");
    cue.onclick=()=>{
      $("listen").currentTime=shot.start;$("listen").play().catch(()=>{});
    };
    row.className="shot";controls.className="settings";
    for(const key of ["focus","camera","sfx"]){
      const label=text("label",key==="sfx"?"Sound":cap(key));
      const select=document.createElement("select");
      fill(select,key==="focus"?opts.focus[board.world]:opts[key]);
      select.value=shot[key];
      select.onchange=()=>{
        shot[key]=select.value;
        $("raw").value=JSON.stringify(board,null,2);
      };
      label.append(select);controls.append(label);
    }
    row.append(cue,text("p",shot.caption||"Shot "+(i+1)),controls);return row;
  }));
}
$("raw").onchange=()=>{
  try{
    board=JSON.parse($("raw").value);
    drawShots();
    $("boardError").textContent="";
  }catch(err){$("boardError").textContent="Check the JSON. "+err.message}
};
$("edit").onclick=async()=>{
  try{
    const id=current.id;
    board=await api(path(id)+"/files/board.json");
    $("boardError").textContent="";
    $("listen").src=file(id,"voice.wav");$("player").pause();
    $("raw").value=JSON.stringify(board,null,2);
    drawShots();openPane("editor","Storyboard");
  }catch(err){error(err)}
};
$("rerender").onclick=async()=>{
  $("rerender").disabled=true;
  try{
    show(await api(path(current.id)+"/retry",{render:true,board:JSON.parse($("raw").value)}))
  }catch(err){$("boardError").textContent=err.message}
  finally{$("rerender").disabled=false}
};
async function init(){
  opts=await api("options");
  for(const id of ["world","planner","tts","quality","model","align","fps"])fill($(id),opts[id]);
  fill($("language"),["en","hi","hi-Latn","ur","fr","de","es","pt","ar","ja","zh","tr","it","ru","auto"]);
  choose(style);syncForm();await historyList();
}
init().catch(error);
