function setInputValue(element, value) {
  if (!element) return;
  element.focus();
  element.value = value;
  element.dispatchEvent(new Event("input", { bubbles: true }));
  element.dispatchEvent(new Event("change", { bubbles: true }));
}

function findUsernameField() {
  return (
    document.querySelector('input[type="email"]') ||
    document.querySelector('input[name*="email" i]') ||
    document.querySelector('input[name*="user" i]') ||
    document.querySelector('input[name*="login" i]') ||
    document.querySelector('input[type="text"]')
  );
}

function findPasswordField() {
  return document.querySelector('input[type="password"]');
}

chrome.runtime.onMessage.addListener((message, sender, sendResponse) => {
  if (message.action === "AUTOFILL_CREDENTIALS") {
    const { username, password } = message.payload || {};

    const usernameField = findUsernameField();
    const passwordField = findPasswordField();

    if (usernameField) setInputValue(usernameField, username);
    if (passwordField) setInputValue(passwordField, password);

    sendResponse({ success: true });
  }
});