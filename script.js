async function sendMessage() {
    const input = document.getElementById("messageInput");
    const chatBox = document.getElementById("chatBox");

    const message = input.value.trim();

    if (message === "") {
        return;
    }

    // Show user message
    const userMessage = document.createElement("div");
    userMessage.className = "message user-message";
    userMessage.innerHTML = `<strong>You:</strong><br>${message}`;

    chatBox.appendChild(userMessage);

    input.value = "";

    // Show typing indicator
    const typingMessage = document.createElement("div");
    typingMessage.className = "message bot-message";
    typingMessage.id = "typingMessage";
    typingMessage.innerHTML = "<strong>AI:</strong><br>Typing...";

    chatBox.appendChild(typingMessage);
    chatBox.scrollTop = chatBox.scrollHeight;

    try {
        const response = await fetch("/chat", {
            method: "POST",
            headers: {
                "Content-Type": "application/json"
            },
            body: JSON.stringify({
                message: message
            })
        });

        const data = await response.json();
        await new Promise(resolve => setTimeout(resolve, 1000));

        // Remove typing indicator
        const typingElement = document.getElementById("typingMessage");

        if (typingElement) {
            typingElement.remove();
        }

        // Show bot response
        const botMessage = document.createElement("div");
        botMessage.className = "message bot-message";
        botMessage.innerHTML = `<strong>AI:</strong><br>${data.reply}`;

        chatBox.appendChild(botMessage);

        chatBox.scrollTop = chatBox.scrollHeight;

    } catch (error) {

        const typingElement = document.getElementById("typingMessage");

        if (typingElement) {
            typingElement.remove();
        }

        const errorMessage = document.createElement("div");
        errorMessage.className = "message bot-message";
        errorMessage.innerHTML =
            "<strong>AI:</strong><br>Something went wrong.";

        chatBox.appendChild(errorMessage);
    }
}
function quickQuestion(question) {
    const input = document.getElementById("messageInput");

    input.value = question;

    sendMessage();
}
document.getElementById("messageInput").addEventListener("keydown", function(event) {
    if (event.key === "Enter") {
        event.preventDefault();
        sendMessage();
    }
});
function clearChat() {
    const chatBox = document.getElementById("chatBox");

    chatBox.innerHTML = `
        <div class="message bot-message">
            <strong>AI:</strong><br>
            Hello! 👋 How can I help you today?
        </div>
    `;
}