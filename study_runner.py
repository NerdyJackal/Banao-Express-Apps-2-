
import json
import random
import streamlit as st
import streamlit.components.v1 as components


def render_study_runner(questions, height=720):
    """Render an educational three-lane endless runner."""

    if not questions:
        st.warning("Generate a quiz from your notes before playing Study Runner.")
        return

    # Normalize quiz questions
    game_questions = []

    for q in questions:
        question = q.get("question", q.get("text", ""))
        options = q.get("options", q.get("choices", []))
        answer = q.get(
            "correct_answer",
            q.get("answer", q.get("correct", ""))
        )
        explanation = q.get("explanation", "Review this concept in your notes.")

        if not question or len(options) < 2:
            continue

        if isinstance(answer, int) and 0 <= answer < len(options):
            answer_index = answer
        else:
            answer_index = next(
                (i for i, option in enumerate(options)
                 if str(option).strip().lower() == str(answer).strip().lower()),
                -1
            )

        if answer_index == -1:
            continue

        game_questions.append({
            "question": str(question),
            "options": [str(x) for x in options],
            "answer": answer_index,
            "explanation": str(explanation)
        })

    if not game_questions:
        st.error("No usable questions found. Generate a new quiz first.")
        return

    # Randomize question order
    random.shuffle(game_questions)

    payload = json.dumps(game_questions).replace("</", "<\\/")

    html = r"""
<!DOCTYPE html>
<html>
<head>
<meta name="viewport" content="width=device-width, initial-scale=1">
<style>
*{box-sizing:border-box}
body{
 margin:0;background:#080b16;color:white;
 font-family:Arial,sans-serif;overflow:hidden
}
.game{
 position:relative;width:100%;height:680px;
 max-width:900px;margin:auto;overflow:hidden;
 border:1px solid #29304a;border-radius:20px;
 background:linear-gradient(#111a36,#10152b 55%,#080b16);
}
.header{
 position:absolute;top:15px;left:0;width:100%;
 display:flex;justify-content:space-around;
 z-index:5;font-weight:bold
}
.stat{
 background:#171f38;padding:10px 16px;
 border:1px solid #303c60;border-radius:12px
}
.track{
 position:absolute;left:10%;right:10%;top:0;bottom:0;
 background:linear-gradient(90deg,#11182c,#202b48,#11182c);
 border-left:3px solid #53617f;
 border-right:3px solid #53617f;
 overflow:hidden
}
.lane-line{
 position:absolute;top:0;bottom:0;width:2px;
 background:repeating-linear-gradient(
 to bottom,#8290b4 0 35px,transparent 35px 70px
 );
 opacity:.35
}
.lane-line.one{left:33.33%}
.lane-line.two{left:66.66%}
.player{
 position:absolute;bottom:85px;left:50%;
 width:42px;height:55px;border-radius:15px 15px 8px 8px;
 background:linear-gradient(135deg,#a78bfa,#5ee7ff);
 box-shadow:0 0 25px #8b5cf6;
 transform:translateX(-50%);
 transition:left .15s;z-index:3
}
.player:before{
 content:"";position:absolute;width:25px;height:25px;
 background:#e5e7eb;border-radius:50%;
 top:-19px;left:9px
}
.object{
 position:absolute;left:50%;transform:translateX(-50%);
 z-index:2
}
.coin{
 width:24px;height:24px;border-radius:50%;
 background:#facc15;border:4px solid #fff0a3;
 box-shadow:0 0 18px #facc15
}
.barrier{
 width:55px;height:50px;border-radius:8px;
 background:linear-gradient(135deg,#fb7185,#be123c);
 border:2px solid #fecdd3;
 box-shadow:0 0 16px #fb7185
}
.question-box{
 display:none;position:absolute;z-index:10;
 top:50%;left:50%;transform:translate(-50%,-50%);
 width:88%;max-width:540px;padding:23px;
 border-radius:18px;background:#111a31;
 border:1px solid #8b5cf6;
 box-shadow:0 0 50px #000b;
}
.question-box h3{line-height:1.45}
.question-box button{
 width:100%;padding:12px;margin:5px 0;
 color:white;background:#202c49;border:1px solid #465477;
 border-radius:10px;text-align:left;cursor:pointer
}
.question-box button:hover{background:#51418c}
.feedback{margin-top:12px;line-height:1.5}
.overlay{
 position:absolute;inset:0;z-index:20;
 background:#080b16ed;display:flex;
 align-items:center;justify-content:center;
 text-align:center;padding:25px
}
.panel{max-width:450px}
.panel h1{font-size:35px;color:#a78bfa}
.main-btn{
 background:linear-gradient(90deg,#8b5cf6,#06b6d4);
 color:white;border:0;padding:14px 28px;
 border-radius:12px;font-size:16px;
 font-weight:bold;cursor:pointer
}
.controls{
 position:absolute;bottom:17px;width:100%;
 display:flex;justify-content:space-around;z-index:5
}
.controls button{
 width:75px;height:48px;border-radius:12px;
 border:1px solid #53617f;background:#1b2742;
 color:white;font-size:22px
}
.hint{color:#9ca9c7;font-size:12px;margin-top:12px}
</style>
</head>
<body>
<div class="game">
 <div class="header">
  <div class="stat">⭐ <span id="score">0</span></div>
  <div class="stat">🪙 <span id="coins">0</span></div>
  <div class="stat">⚡ Level <span id="level">1</span></div>
 </div>

 <div class="track" id="track">
  <div class="lane-line one"></div>
  <div class="lane-line two"></div>
  <div class="player" id="player"></div>
 </div>

 <div class="question-box" id="questionBox">
  <div style="color:#a78bfa;font-weight:bold">KNOWLEDGE GATE</div>
  <h3 id="question"></h3>
  <div id="answers"></div>
  <div class="feedback" id="feedback"></div>
 </div>

 <div class="controls">
  <button onclick="move(-1)">←</button>
  <button onclick="move(1)">→</button>
 </div>

 <div class="overlay" id="overlay">
  <div class="panel">
   <div style="font-size:55px">🏃</div>
   <h1>STUDY RUNNER</h1>
   <p>Run, collect knowledge tokens and answer questions to master your topic.</p>
   <button class="main-btn" onclick="startGame()">START RUN</button>
   <div class="hint">Use ← → or A / D keys. Mobile: swipe or tap arrows.</div>
  </div>
 </div>
</div>

<script>
const questions = QUESTIONS_PLACEHOLDER;

let lane=1,score=0,coins=0,level=1;
let running=false,paused=false;
let objects=[],questionIndex=0;
let speed=4,spawnTimer=0,questionTimer=0;
let animation=null,lastTime=0;

const track=document.getElementById("track");
const player=document.getElementById("player");
const overlay=document.getElementById("overlay");

function updatePlayer(){
 player.style.left=(16.67+lane*33.33)+"%";
}

function move(direction){
 if(!running || paused)return;
 lane=Math.max(0,Math.min(2,lane+direction));
 updatePlayer();
}

document.addEventListener("keydown",e=>{
 if(e.key==="ArrowLeft"||e.key.toLowerCase()==="a")move(-1);
 if(e.key==="ArrowRight"||e.key.toLowerCase()==="d")move(1);
});

let touchX=0;
track.addEventListener("touchstart",e=>{
 touchX=e.touches[0].clientX;
},{passive:true});
track.addEventListener("touchend",e=>{
 let diff=e.changedTouches[0].clientX-touchX;
 if(Math.abs(diff)>25)move(diff>0?1:-1);
},{passive:true});

function createObject(type){
 let laneNumber=Math.floor(Math.random()*3);
 let el=document.createElement("div");
 el.className="object "+(type==="coin"?"coin":"barrier");
 el.style.left=(16.67+laneNumber*33.33)+"%";
 el.style.top="-45px";
 track.appendChild(el);
 objects.push({el,lane:laneNumber,y:-45,type});
}

function updateObjects(delta){
 let distance=speed*delta/16;
 objects.forEach(o=>{
  o.y+=distance;
  o.el.style.top=o.y+"px";

  if(o.y>490 && o.y<555 && o.lane===lane){
   if(o.type==="coin"){
    coins++;score+=10;
    document.getElementById("coins").textContent=coins;
    document.getElementById("score").textContent=score;
    o.y=1000;
   }else{
    o.y=1000;
    score=Math.max(0,score-5);
    document.getElementById("score").textContent=score;
   }
  }
 });
 objects=objects.filter(o=>{
  if(o.y>700){o.el.remove();return false}
  return true;
 });
}

function showQuestion(){
 if(!running || paused)return;
 paused=true;
 let q=questions[questionIndex%questions.length];
 questionIndex++;

 document.getElementById("question").textContent=q.question;
 document.getElementById("feedback").textContent="";
 let answers=document.getElementById("answers");
 answers.innerHTML="";

 q.options.forEach((option,index)=>{
  let btn=document.createElement("button");
  btn.textContent=String.fromCharCode(65+index)+". "+option;
  btn.onclick=()=>answerQuestion(index,q);
  answers.appendChild(btn);
 });

 document.getElementById("questionBox").style.display="block";
}

function answerQuestion(index,q){
 let feedback=document.getElementById("feedback");
 let buttons=document.querySelectorAll("#answers button");
 buttons.forEach(b=>b.disabled=true);

 if(index===q.answer){
  score+=100;
  feedback.innerHTML="✅ Correct! +100 points";
 }else{
  feedback.innerHTML="❌ Not quite. Correct answer: "+
   q.options[q.answer]+"<br><br>"+q.explanation;
 }
 document.getElementById("score").textContent=score;

 setTimeout(()=>{
  document.getElementById("questionBox").style.display="none";
  paused=false;
  questionTimer=0;
 },2200);
}

function gameLoop(timestamp){
 if(!running)return;
 let delta=Math.min(timestamp-lastTime||16,40);
 lastTime=timestamp;

 if(!paused){
  spawnTimer+=delta;
  questionTimer+=delta;

  if(spawnTimer>Math.max(450,1100-level*100)){
   createObject(Math.random()<0.55?"coin":"barrier");
   spawnTimer=0;
  }

  updateObjects(delta);
  level=1+Math.floor(score/250);
  speed=4+level*.4;
  document.getElementById("level").textContent=level;

  if(questionTimer>12000){
   questionTimer=0;
   showQuestion();
  }
 }
 animation=requestAnimationFrame(gameLoop);
}

function startGame(){
 objects.forEach(o=>o.el.remove());
 objects=[];
 lane=1;score=0;coins=0;level=1;
 questionIndex=0;speed=4;
 spawnTimer=0;questionTimer=0;
 paused=false;running=true;lastTime=0;

 updatePlayer();
 document.getElementById("score").textContent=0;
 document.getElementById("coins").textContent=0;
 document.getElementById("level").textContent=1;
 document.getElementById("questionBox").style.display="none";
 overlay.style.display="none";

 if(animation)cancelAnimationFrame(animation);
 animation=requestAnimationFrame(gameLoop);
}

// End run when the player chooses to stop.
function endRun(){
 running=false;
 if(animation)cancelAnimationFrame(animation);
 overlay.innerHTML=`
  <div class="panel">
   <h1>RUN COMPLETE!</h1>
   <h2>${score} points</h2>
   <p>Knowledge tokens collected: ${coins}</p>
   <p>Questions attempted: ${questionIndex}</p>
   <button class="main-btn" onclick="startGame()">PLAY AGAIN</button>
  </div>`;
 overlay.style.display="flex";
}
</script>
</body>
</html>
"""
    html = html.replace("QUESTIONS_PLACEHOLDER", payload)

    components.html(html, height=height, scrolling=False)
