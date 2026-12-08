// Voice-note recorder: records from the microphone and adds the result
// to the file input, so it uploads together with any other attachments.
(function () {
  const btn = document.getElementById("recBtn");
  const status = document.getElementById("recStatus");
  const preview = document.getElementById("recPreview");
  const input = document.getElementById("files");
  const list = document.getElementById("fileList");
  if (!btn || !input) return;

  function showFiles() {
    list.textContent = input.files.length
      ? "Selected: " + Array.from(input.files).map(f => f.name).join(", ")
      : "";
  }
  input.addEventListener("change", showFiles);

  if (!navigator.mediaDevices || !window.MediaRecorder) {
    btn.disabled = true;
    status.textContent = "Recording isn't supported in this browser.";
    return;
  }

  let recorder = null, chunks = [], timer = null, seconds = 0;

  function tick() {
    seconds++;
    status.textContent = "Recording… " + Math.floor(seconds / 60) + ":" + String(seconds % 60).padStart(2, "0");
  }

  btn.addEventListener("click", async function () {
    if (recorder && recorder.state === "recording") { recorder.stop(); return; }
    try {
      const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
      recorder = new MediaRecorder(stream);
      chunks = []; seconds = 0;
      recorder.ondataavailable = e => { if (e.data.size) chunks.push(e.data); };
      recorder.onstop = function () {
        clearInterval(timer);
        stream.getTracks().forEach(t => t.stop());
        const type = recorder.mimeType || "audio/webm";
        const ext = type.includes("ogg") ? "ogg" : type.includes("mp4") ? "m4a" : "webm";
        const stamp = new Date().toISOString().slice(0, 16).replace(/[:T]/g, "-");
        const file = new File([new Blob(chunks, { type })], "voice-note-" + stamp + "." + ext, { type });
        const dt = new DataTransfer();
        Array.from(input.files).forEach(f => dt.items.add(f));
        dt.items.add(file);
        input.files = dt.files;
        preview.src = URL.createObjectURL(file);
        preview.hidden = false;
        btn.textContent = "🎙️ Record another";
        status.textContent = "Voice note added — it uploads when you save.";
        showFiles();
      };
      recorder.start();
      btn.textContent = "⏹ Stop recording";
      status.textContent = "Recording… 0:00";
      timer = setInterval(tick, 1000);
    } catch (err) {
      status.textContent = "Couldn't access the microphone. Allow permission and try again.";
    }
  });
})();
