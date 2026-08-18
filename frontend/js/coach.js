/**
 * NutriFit AI - NutriFit AI Coach Chatbot Controller
 */

let coachChatSessionId = "session_" + Math.random().toString(36).substring(7);

document.addEventListener("DOMContentLoaded", () => {
  const formChat = document.getElementById("form-coach-chat");
  const inputChat = document.getElementById("coach-chat-input");
  const messagesBox = document.getElementById("coach-chat-messages");

  // Initial Welcome Message
  if (messagesBox && messagesBox.children.length === 0) {
    appendCoachMessage("assistant", "Hello! I am your NutriFit AI Coach. 🥗⚡\n\nI have access to your live goal, target calories, remaining macros, and budget. Ask me anything like:\n• *'Can I eat biryani today?'*\n• *'I only have ₹100 left for food today'*\n• *'Give me a 30g protein snack'*");
  }

  // Quick Prompt Pills
  document.querySelectorAll(".quick-prompt-pill").forEach(pill => {
    pill.addEventListener("click", () => {
      const promptText = pill.getAttribute("data-prompt");
      if (promptText) {
        inputChat.value = promptText;
        formChat.dispatchEvent(new Event("submit"));
      }
    });
  });

  // Chat Form Submit
  if (formChat) {
    formChat.addEventListener("submit", async (e) => {
      e.preventDefault();
      const message = inputChat.value.trim();
      if (!message) return;

      appendCoachMessage("user", message);
      inputChat.value = "";

      // Typing placeholder
      const typingElem = appendCoachMessage("assistant", '<i class="fa-solid fa-spinner fa-spin"></i> NutriFit Coach is thinking...', true);

      try {
        const res = await apiRequest("/api/coach/chat", "POST", {
          message: message,
          session_id: coachChatSessionId
        });

        typingElem.remove();
        appendCoachMessage("assistant", res.reply);
      } catch (err) {
        typingElem.remove();
        appendCoachMessage("assistant", `Sorry, I encountered an issue: ${err.message}`);
      }
    });
  }
});

function appendCoachMessage(role, text, isHtml = false) {
  const box = document.getElementById("coach-chat-messages");
  if (!box) return null;

  const bubble = document.createElement("div");
  bubble.className = `chat-bubble ${role === 'user' ? 'user' : 'bot'}`;

  if (isHtml) {
    bubble.innerHTML = text;
  } else {
    // Simple markdown-style format: bold, bullet points, newlines
    let formatted = text
      .replace(/\*\*(.*?)\*\*/g, '<strong>$1</strong>')
      .replace(/\*(.*?)\*/g, '<em>$1</em>')
      .replace(/\n/g, '<br>');
    bubble.innerHTML = formatted;
  }

  box.appendChild(bubble);
  box.scrollTop = box.scrollHeight;
  return bubble;
}
