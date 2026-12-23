async function api(path, data) {
  const r = await fetch(path, {method:"POST", headers:{"Content-Type":"application/json"}, body:JSON.stringify(data||{})});
  const j = await r.json().catch(()=>({}));
  if(!r.ok) throw new Error(j.error || "حدث خطأ");
  return j;
}
function status(s){document.getElementById("status").textContent=s}
async function login(){try{await api("/api/access",{key:document.getElementById("key").value});status("تم تسجيل الدخول. حدّث قائمة الرومات.");await loadChannels()}catch(e){status(e.message)}}
async function loadChannels(){try{const r=await fetch("/api/channels");const j=await r.json();if(!r.ok)throw Error(j.error);const s=document.getElementById("channels");s.innerHTML='<option value="">اختر رومًا</option>';j.forEach(c=>{const o=document.createElement("option");o.value=c.id;o.textContent="# "+c.name;s.appendChild(o)});status("تم تحميل "+j.length+" روم.")}catch(e){status(e.message)}}
async function renameChannel(){const id=document.getElementById("channels").value;const name=document.getElementById("newName").value.trim();if(!id||!name)return status("اختر رومًا واكتب الاسم أولاً.");if(!confirm("تأكيد تغيير اسم الروم المحدد إلى: "+name+" ؟"))return;try{await api("/api/rename",{channel_id:id,name});status("تم تغيير اسم الروم إلى "+name);await loadChannels()}catch(e){status(e.message)}}
async function announce(){const id=document.getElementById("channels").value;const message=document.getElementById("message").value.trim();if(!id||!message)return status("اختر رومًا واكتب الرسالة أولاً.");if(!confirm("سيتم إرسال الرسالة إلى الروم المحدد فقط. متابعة؟"))return;try{await api("/api/announce",{channel_id:id,message});status("تم إرسال الرسالة.")}catch(e){status(e.message)}}
if("serviceWorker" in navigator) navigator.serviceWorker.register("/static/sw.js").catch(()=>{});
