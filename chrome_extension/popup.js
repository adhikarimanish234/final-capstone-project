const qs = (id) => document.getElementById(id);
let vaultItems = [];

function setStatus(message, isError = false) {
  const status = qs("status");
  status.textContent = message;
  status.style.color = isError ? "#fca5a5" : "#86efac";
}

async function getStoredSettings() {
  const data = await chrome.storage.local.get(["apiBase", "token", "masterPassword"]);
  return {
    apiBase: data.apiBase || "http://127.0.0.1:5051",
    token: data.token || "",
    masterPassword: data.masterPassword || ""
  };
}

async function saveSettings(settings) {
  await chrome.storage.local.set(settings);
}

async function apiFetch(path, options = {}) {
  const { apiBase, token } = await getStoredSettings();

  const headers = options.headers || {};
  headers["Content-Type"] = "application/json";

  if (token) {
    headers["Authorization"] = `Bearer ${token}`;
  }

  const response = await fetch(`${apiBase}${path}`, {
    ...options,
    headers
  });

  const data = await response.json().catch(() => ({}));

  if (!response.ok) {
    throw new Error(data.error || data.message || `Request failed (${response.status})`);
  }

  return data;
}

async function getCurrentTab() {
  const tabs = await chrome.tabs.query({ active: true, currentWindow: true });
  return tabs[0];
}

function normalizeWebsiteFromUrl(url) {
  try {
    const u = new URL(url);
    return u.hostname.replace(/^www\./, "").toLowerCase();
  } catch {
    return "";
  }
}

function copyText(text) {
  navigator.clipboard.writeText(text);
}

function renderVault(items) {
  const container = qs("vaultList");

  if (!items || items.length === 0) {
    container.innerHTML = `<div class="vault-item">No saved passwords found.</div>`;
    return;
  }

  container.innerHTML = items.map(item => `
    <div class="vault-item">
      <div class="vault-site">${item.website}</div>
      <div class="vault-user">${item.username}</div>
      <div class="vault-note">${item.notes || ""}</div>
      <div class="vault-actions">
        <button class="copy-user" data-user="${item.username}">Copy User</button>
        <button class="delete-item danger" data-site="${item.website}" data-user="${item.username}">Delete</button>
      </div>
    </div>
  `).join("");

  document.querySelectorAll(".copy-user").forEach(btn => {
    btn.addEventListener("click", () => {
      copyText(btn.dataset.user);
      setStatus("Username copied");
    });
  });

  document.querySelectorAll(".delete-item").forEach(btn => {
    btn.addEventListener("click", async () => {
      try {
        await apiFetch("/delete", {
          method: "DELETE",
          body: JSON.stringify({
            website: btn.dataset.site,
            username: btn.dataset.user
          })
        });

        setStatus("Password deleted");
        await loadVault();
      } catch (err) {
        setStatus(err.message, true);
      }
    });
  });
}

async function loadVault() {
  try {
    const data = await apiFetch("/list", { method: "GET" });
    vaultItems = data.items || [];
    renderVault(vaultItems);
  } catch {
    qs("vaultList").innerHTML = `<div class="vault-item">Login required or no data yet.</div>`;
  }
}

document.addEventListener("DOMContentLoaded", async () => {
  const settings = await getStoredSettings();
  qs("apiBase").value = settings.apiBase;
  qs("masterPassword").value = settings.masterPassword;

  const tab = await getCurrentTab();
  const site = normalizeWebsiteFromUrl(tab.url || "");
  qs("website").value = site;

  await loadVault();
});

qs("saveApiBase").addEventListener("click", async () => {
  await saveSettings({ apiBase: qs("apiBase").value.trim() });
  setStatus("API URL saved");
});

qs("setMaster").addEventListener("click", async () => {
  try {
    const masterPassword = qs("masterPassword").value.trim();

    const data = await apiFetch("/set-master", {
      method: "POST",
      body: JSON.stringify({ master_password: masterPassword })
    });

    await saveSettings({ masterPassword });
    setStatus(data.message || "Master password set");
  } catch (err) {
    setStatus(err.message, true);
  }
});

qs("login").addEventListener("click", async () => {
  try {
    const masterPassword = qs("masterPassword").value.trim();

    const data = await apiFetch("/login", {
      method: "POST",
      body: JSON.stringify({ master_password: masterPassword })
    });

    await saveSettings({
      token: data.token,
      masterPassword
    });

    setStatus("Login successful");
    await loadVault();
  } catch (err) {
    setStatus(err.message, true);
  }
});

qs("logout").addEventListener("click", async () => {
  try {
    await apiFetch("/logout", {
      method: "POST",
      body: JSON.stringify({})
    });

    await saveSettings({ token: "" });
    setStatus("Logged out");
    qs("vaultList").innerHTML = `<div class="vault-item">Logged out.</div>`;
  } catch (err) {
    setStatus(err.message, true);
  }
});

qs("togglePassword").addEventListener("click", () => {
  const field = qs("password");
  if (field.type === "password") {
    field.type = "text";
    qs("togglePassword").textContent = "Hide";
  } else {
    field.type = "password";
    qs("togglePassword").textContent = "Show";
  }
});

qs("generatePassword").addEventListener("click", async () => {
  try {
    const data = await apiFetch("/generate-password", {
      method: "POST",
      body: JSON.stringify({ length: 16 })
    });

    qs("password").value = data.generated_password;
    setStatus("Password generated");
  } catch (err) {
    setStatus(err.message, true);
  }
});

qs("checkStrength").addEventListener("click", async () => {
  try {
    const password = qs("password").value;

    const data = await apiFetch("/check-strength", {
      method: "POST",
      body: JSON.stringify({ password })
    });

    qs("strengthResult").innerHTML = `
      <b>Strength:</b> ${data.strength}<br>
      <b>Score:</b> ${data.score}<br>
      <b>Feedback:</b> ${data.feedback.length ? data.feedback.join(", ") : "Looks good"}
    `;

    setStatus("Strength checked");
  } catch (err) {
    setStatus(err.message, true);
  }
});

qs("savePassword").addEventListener("click", async () => {
  try {
    const website = qs("website").value.trim().toLowerCase();
    const username = qs("username").value.trim();
    const password = qs("password").value;
    const notes = qs("notes").value.trim();
    const masterPassword = qs("masterPassword").value.trim();

    if (!website || !username || !password || !masterPassword) {
      setStatus("Fill website, username, password, and master password", true);
      return;
    }

    const data = await apiFetch("/save", {
      method: "POST",
      body: JSON.stringify({
        website,
        username,
        password,
        notes,
        master_password: masterPassword
      })
    });

    setStatus(data.message || "Password saved successfully");
    qs("password").value = "";
    await loadVault();
  } catch (err) {
    setStatus(err.message, true);
  }
});

qs("listPasswords").addEventListener("click", async () => {
  await loadVault();
  setStatus("Vault refreshed");
});

qs("searchVault").addEventListener("input", () => {
  const query = qs("searchVault").value.trim().toLowerCase();
  const filtered = vaultItems.filter(item =>
    item.website.toLowerCase().includes(query) ||
    item.username.toLowerCase().includes(query)
  );
  renderVault(filtered);
});

qs("exportVault").addEventListener("click", async () => {
  try {
    const data = await apiFetch("/list", { method: "GET" });
    const blob = new Blob([JSON.stringify(data.items, null, 2)], { type: "application/json" });
    const url = URL.createObjectURL(blob);

    chrome.downloads.download({
      url: url,
      filename: "vault_backup.json",
      saveAs: true
    });

    setStatus("Vault exported");
  } catch (err) {
    setStatus(err.message, true);
  }
});

qs("autofillCurrent").addEventListener("click", async () => {
  try {
    const masterPassword = qs("masterPassword").value.trim();
    const tab = await getCurrentTab();
    const website = normalizeWebsiteFromUrl(tab.url || "");

    const data = await apiFetch(`/get?website=${encodeURIComponent(website)}&master_password=${encodeURIComponent(masterPassword)}`, {
      method: "GET"
    });

    if (!data.items || data.items.length === 0) {
      setStatus("No saved credentials for this site", true);
      return;
    }

    const item = data.items[0];

    await chrome.tabs.sendMessage(tab.id, {
      action: "AUTOFILL_CREDENTIALS",
      payload: {
        username: item.username,
        password: item.password
      }
    });

    setStatus(`Autofilled for ${website}`);
  } catch (err) {
    setStatus(err.message, true);
  }
});