/* Support Assistant chat — posts to /api/chat, keeps short history for context. */
(function () {
  const log = document.getElementById("chatlog");
  const form = document.getElementById("chatform");
  const input = document.getElementById("chatinput");
  const send = document.getElementById("send");
  const errBox = document.getElementById("error");
  const history = []; // [{role, content}]

  function addMsg(role, text) {
    const wrap = document.createElement("div");
    wrap.className = "msg " + (role === "user" ? "user" : "bot");
    const avatar = document.createElement("span");
    avatar.className = "avatar";
    avatar.textContent = role === "user" ? "🧑" : "🤖";
    const bubble = document.createElement("div");
    bubble.className = "bubble";
    bubble.textContent = text;
    wrap.append(avatar, bubble);
    log.appendChild(wrap);
    log.scrollTop = log.scrollHeight;
    return bubble;
  }

  function addTyping() {
    const wrap = document.createElement("div");
    wrap.className = "msg bot typing";
    wrap.innerHTML = '<span class="avatar">🤖</span><div class="bubble dots"><span></span><span></span><span></span></div>';
    log.appendChild(wrap);
    log.scrollTop = log.scrollHeight;
    return wrap;
  }

  async function ask(question) {
    errBox.hidden = true;
    addMsg("user", question);
    history.push({ role: "user", content: question });
    input.value = "";
    input.disabled = send.disabled = true;
    const typing = addTyping();

    try {
      const r = await fetch("/api/chat", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ message: question, history: history.slice(0, -1) }),
      });
      const data = await r.json();
      typing.remove();
      if (!r.ok || data.error) {
        addMsg("bot", data.error || "Sorry, something went wrong. Please try again.");
      } else {
        addMsg("bot", data.answer);
        history.push({ role: "assistant", content: data.answer });
      }
    } catch (e) {
      typing.remove();
      addMsg("bot", "Sorry — I couldn't reach the server. Please try again.");
    } finally {
      input.disabled = send.disabled = false;
      input.focus();
    }
  }

  form.addEventListener("submit", (e) => {
    e.preventDefault();
    const q = input.value.trim();
    if (q) ask(q);
  });

  document.querySelectorAll("#suggestions .sample").forEach((btn) =>
    btn.addEventListener("click", () => ask(btn.dataset.q))
  );

  input.focus();
})();
