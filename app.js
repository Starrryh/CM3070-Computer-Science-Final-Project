// ===============================
// Smart Sumai Navi - Frontend JS
// ===============================

// ===== API endpoints =====
const API_BASE = "http://127.0.0.1:8000";   // ← Backend URL
const TRANSCRIBE_URL = `${API_BASE}/api/transcribe`;
const ADVISE_URL     = `${API_BASE}/api/advise`;

// ===== DOM =====
const chatBox   = document.getElementById('chat-box');
const textInput = document.getElementById('text-input');
const sendBtn   = document.getElementById('send-btn');
const micBtn    = document.getElementById('mic-btn');

// ===== Chat rendering =====
function appendMessage(role, text){
  const row = document.createElement('div');
  row.className = `msg ${role}`;

  const avatar = document.createElement('div');
  avatar.className = 'avatar';
  avatar.textContent = role === 'user' ? 'U' : 'AI';

  const bubble = document.createElement('div');
  bubble.className = 'bubble';
  bubble.textContent = text;

  if(role === 'user'){ row.appendChild(bubble); row.appendChild(avatar); }
  else { row.appendChild(avatar); row.appendChild(bubble); }

  chatBox.appendChild(row);
  chatBox.scrollTop = chatBox.scrollHeight;
}

function appendThinking(placeholder='Thinking…'){
  const row = document.createElement('div');
  row.className = 'msg assistant';
  const avatar = document.createElement('div');
  avatar.className = 'avatar';
  avatar.textContent = 'AI';
  const bubble = document.createElement('div');
  bubble.className = 'bubble';
  bubble.textContent = placeholder;
  row.appendChild(avatar); row.appendChild(bubble);
  chatBox.appendChild(row);
  chatBox.scrollTop = chatBox.scrollHeight;
  return bubble; // Message replacement for later
}

// ===== HTTP helpers =====
async function postJSON(url, payload){
  const resp = await fetch(url, {
    method: 'POST',
    headers: {'Content-Type':'application/json'},
    body: JSON.stringify(payload),
  });
  if(!resp.ok){
    const msg = await resp.text().catch(()=> '');
    throw new Error(`POST ${url} failed: ${resp.status} ${msg}`);
  }
  return resp.json();
}

async function postBinary(url, blob, contentType){
  const resp = await fetch(url, {
    method: 'POST',
    headers: {'Content-Type': contentType},
    body: await blob.arrayBuffer(),
  });
  if(!resp.ok){
    const msg = await resp.text().catch(()=> '');
    throw new Error(`POST ${url} failed: ${resp.status} ${msg}`);
  }
  return resp.json();
}

// ===== Text flow =====
async function sendText(){
  const text = (textInput.value || '').trim();
  if(!text) return;

  appendMessage('user', text);
  textInput.value = '';

  const thinking = appendThinking('Generating advice...');
  try{
    const { advice } = await postJSON(ADVISE_URL, { text });
    thinking.textContent = advice || '（No response）';
  }catch(e){
    console.error(e);
    thinking.textContent = 'An error has occurred. Please try again after some time.';
  }
}

sendBtn.addEventListener('click', sendText);
textInput.addEventListener('keydown', (e)=>{
  if(e.key === 'Enter' && (e.metaKey || e.ctrlKey)) sendText();
});

// ===== Mic recording (WebM) =====
let mediaRecorder = null;
let chunks = [];
let recording = false;
let startTs = 0;

function setRecordingUI(on){
  recording = on;
  if(on) micBtn.classList.add('recording');
  else   micBtn.classList.remove('recording');
}

async function startRecording(){
  chunks = [];
  const stream = await navigator.mediaDevices.getUserMedia({
    audio: { channelCount:1, noiseSuppression:true, echoCancellation:true }
  });

  const mime = MediaRecorder.isTypeSupported('audio/webm') ? 'audio/webm' : undefined;
  mediaRecorder = new MediaRecorder(stream, mime ? { mimeType: mime } : undefined);

  mediaRecorder.ondataavailable = (e)=> { if(e.data && e.data.size) chunks.push(e.data); };

  mediaRecorder.onstop = async () => {
    try{
      const blob = new Blob(chunks, { type: 'audio/webm' });

      // The recording is too short/silence prevention measures.
      if(!blob || blob.size < 1000){
        appendMessage('assistant', 'The recording was too short or silent. Please speak for 2 to 3 seconds before stopping.');
        return;
      }

      const sttBubble = appendThinking('Transcribing the audio…');
      const res = await postBinary(TRANSCRIBE_URL, blob, 'audio/webm');
      if(res.error){
        sttBubble.textContent = `STT error: ${res.error}`;
        console.error('transcribe error:', res.error);
        return;
      }
      const content = (res.text || '').trim() || '(I could not hear/understand that)';
      appendMessage('user', content);

      const advBubble = appendThinking('Generating advice...');
      const { advice } = await postJSON(ADVISE_URL, { text: content });
      advBubble.textContent = advice || '（No response）';
    }catch(e){
      console.error(e);
      appendMessage('assistant', 'An error occurred in audio processing. Please try again.');
    }finally{
      setRecordingUI(false);
      if(mediaRecorder && mediaRecorder.stream){
        mediaRecorder.stream.getTracks().forEach(t => t.stop());
      }
    }
  };

  mediaRecorder.start();
  startTs = performance.now();
  setRecordingUI(true);
}

micBtn.addEventListener('click', async ()=>{
  try{
    if(!recording){
      await startRecording();
    }else{
      // Ensure a minimum recording of 800ms.
      const elapsed = performance.now() - startTs;
      const wait = Math.max(0, 800 - elapsed);
      setTimeout(() => {
        if(mediaRecorder && mediaRecorder.state !== 'inactive') mediaRecorder.stop();
      }, wait);
    }
  }catch(e){
    console.error(e);
    appendMessage('assistant', 'You need permission to use the microphone. Please check your browsers permission settings.');
    setRecordingUI(false);
  }
});

// 初期メッセージ

appendMessage('assistant', 'Hello. Please enter the conditions or press the microphone button to speak.(For example) "3LDK in Kichijoji, budget 80 million yen, 1 child"');

