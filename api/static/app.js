function setStatus(id, message, isError = false) {
  const box = document.getElementById(id);
  if (!box) return;
  box.textContent = message;
  box.style.color = isError ? "#fca5a5" : "#86efac";
}

function getToken() {
  return localStorage.getItem("token") || "";
}

function getMasterPassword() {
  return localStorage.getItem("masterPassword") || "";
}

function saveSession(token, masterPassword) {
  localStorage.setItem("token", token);
  localStorage.setItem("masterPassword", masterPassword);
}

async function apiFetch(path, options = {}) {
  const headers = options.headers || {};
  headers["Content-Type"] = "application/json";

  const token = getToken();
  if (token) {
    headers["Authorization"] = `Bearer ${token}`;
  }

  const response = await fetch(path, {
    ...options,
    headers
  });

  const data = await response.json().catch(() => ({}));

  if (!response.ok) {
    throw new Error(data.error || data.message || `Request failed (${response.status})`);
  }

  return data;
}

function updateStrengthBar(strength) {
  const bar = document.getElementById("strengthFill");
  if (!bar) return;

  if (strength === "Very Weak" || strength === "Weak") {
    bar.style.width = "33%";
    bar.style.background = "#dc2626";
  } else if (strength === "Medium") {
    bar.style.width = "66%";
    bar.style.background = "#f59e0b";
  } else if (strength === "Strong" || strength === "Very Strong") {
    bar.style.width = "100%";
    bar.style.background = "#16a34a";
  } else {
    bar.style.width = "0%";
    bar.style.background = "#dc2626";
  }
}

async function loadVaultIntoPage() {
  const container = document.getElementById("vaultList");
  if (!container) return;

  try {
    const data = await apiFetch("/list", { method: "GET" });
    const items = data.items || [];

    if (!items.length) {
      container.innerHTML = `<div class="vault-item">No saved passwords found.</div>`;
      return;
    }

    container.innerHTML = items.map(item => `
      <div class="vault-item">
        <div class="vault-site">${item.website}</div>
        <div class="vault-user">${item.username}</div>
        <div class="vault-note">${item.notes || ""}</div>
        <div class="vault-actions">
          <button class="delete-btn" data-site="${item.website}" data-user="${item.username}">Delete</button>
        </div>
      </div>
    `).join("");

    document.querySelectorAll(".delete-btn").forEach(btn => {
      btn.addEventListener("click", async () => {
        try {
          await apiFetch("/delete", {
            method: "DELETE",
            body: JSON.stringify({
              website: btn.dataset.site,
              username: btn.dataset.user
            })
          });
          loadVaultIntoPage();
          setStatus("vaultStatus", "Entry deleted");
        } catch (err) {
          setStatus("vaultStatus", err.message, true);
        }
      });
    });
  } catch (err) {
    container.innerHTML = `<div class="vault-item">Login required or no data yet.</div>`;
  }
}

document.addEventListener("DOMContentLoaded", () => {
  const setMasterBtn = document.getElementById("setMasterBtn");
  const loginBtn = document.getElementById("loginBtn");
  const logoutBtn = document.getElementById("logoutBtn");
  const savePasswordBtn = document.getElementById("savePasswordBtn");
  const generatePasswordBtn = document.getElementById("generatePasswordBtn");
  const checkStrengthBtn = document.getElementById("checkStrengthBtn");
  const checkMlStrengthBtn = document.getElementById("checkMlStrengthBtn");
  const refreshVaultBtn = document.getElementById("refreshVaultBtn");
  const searchVault = document.getElementById("searchVault");
  const togglePasswordBtn = document.getElementById("togglePassword");

  if (togglePasswordBtn) {
    togglePasswordBtn.addEventListener("click", () => {
      const input = document.getElementById("strengthPassword");
      if (!input) return;

      if (input.type === "password") {
        input.type = "text";
        togglePasswordBtn.textContent = "🙈";
      } else {
        input.type = "password";
        togglePasswordBtn.textContent = "👁";
      }
    });
  }

  if (setMasterBtn) {
    setMasterBtn.addEventListener("click", async () => {
      try {
        const masterPassword = document.getElementById("masterPassword").value.trim();
        const data = await apiFetch("/set-master", {
          method: "POST",
          body: JSON.stringify({ master_password: masterPassword })
        });
        setStatus("status", data.message);
      } catch (err) {
        setStatus("status", err.message, true);
      }
    });
  }

  if (loginBtn) {
    loginBtn.addEventListener("click", async () => {
      try {
        const masterPassword = document.getElementById("masterPassword").value.trim();
        const data = await apiFetch("/login", {
          method: "POST",
          body: JSON.stringify({ master_password: masterPassword })
        });
        saveSession(data.token, masterPassword);
        setStatus("status", "Login successful");
      } catch (err) {
        setStatus("status", err.message, true);
      }
    });
  }

  if (logoutBtn) {
    logoutBtn.addEventListener("click", async () => {
      try {
        await apiFetch("/logout", {
          method: "POST",
          body: JSON.stringify({})
        });
        localStorage.removeItem("token");
        setStatus("dashboardStatus", "Logged out");
      } catch (err) {
        setStatus("dashboardStatus", err.message, true);
      }
    });
  }

  if (generatePasswordBtn) {
    generatePasswordBtn.addEventListener("click", async () => {
      try {
        const data = await apiFetch("/generate-password", {
          method: "POST",
          body: JSON.stringify({ length: 16 })
        });
        document.getElementById("password").value = data.generated_password;
        setStatus("dashboardStatus", "Password generated");
      } catch (err) {
        setStatus("dashboardStatus", err.message, true);
      }
    });
  }

  if (checkStrengthBtn) {
    checkStrengthBtn.addEventListener("click", async () => {
      try {
        const password = document.getElementById("strengthPassword").value;
        const data = await apiFetch("/check-strength", {
          method: "POST",
          body: JSON.stringify({ password })
        });

        document.getElementById("strengthResult").innerHTML = `
          <b>Strength:</b> ${data.strength}<br>
          <b>Score:</b> ${data.score}<br>
          <b>Feedback:</b> ${data.feedback.length ? data.feedback.join(", ") : "Looks good"}
        `;

        updateStrengthBar(data.strength);
      } catch (err) {
        document.getElementById("strengthResult").textContent = err.message;
      }
    });
  }

  if (checkMlStrengthBtn) {
    checkMlStrengthBtn.addEventListener("click", async () => {
      try {
        const password = document.getElementById("strengthPassword").value;
        const data = await apiFetch("/ml-check-strength", {
          method: "POST",
          body: JSON.stringify({ password })
        });

        const confidence = data.confidence || {};

        document.getElementById("mlStrengthResult").innerHTML = `
          <b>ML Prediction:</b> ${data.predicted_strength}<br>
          <b>Confidence:</b><br>
          Weak: ${confidence.Weak ?? 0}<br>
          Medium: ${confidence.Medium ?? 0}<br>
          Strong: ${confidence.Strong ?? 0}
        `;
      } catch (err) {
        document.getElementById("mlStrengthResult").textContent = err.message;
      }
    });
  }

  if (savePasswordBtn) {
    savePasswordBtn.addEventListener("click", async () => {
      try {
        const website = document.getElementById("website").value.trim().toLowerCase();
        const username = document.getElementById("username").value.trim();
        const password = document.getElementById("password").value;
        const notes = document.getElementById("notes").value.trim();
        const masterPassword =
          document.getElementById("dashboardMasterPassword").value.trim() || getMasterPassword();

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

        setStatus("dashboardStatus", data.message);
      } catch (err) {
        setStatus("dashboardStatus", err.message, true);
      }
    });
  }

  if (refreshVaultBtn) {
    refreshVaultBtn.addEventListener("click", loadVaultIntoPage);
    loadVaultIntoPage();
  }

  if (searchVault) {
    searchVault.addEventListener("input", () => {
      const query = searchVault.value.toLowerCase();
      const items = document.querySelectorAll(".vault-item");
      items.forEach(item => {
        const text = item.textContent.toLowerCase();
        item.style.display = text.includes(query) ? "block" : "none";
      });
    });
    loadVaultIntoPage();
  }
});