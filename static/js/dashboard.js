const API = "";

// Admin login
document.getElementById("loginForm")?.addEventListener("submit", async (e) => {
  e.preventDefault();

  const response = await fetch("/api/admin/login", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      username: document.getElementById("username").value,
      password: document.getElementById("password").value,
    }),
  });

  const data = await response.json();

  if (response.ok) {
    window.location.href = "/portal";
  } else {
    document.getElementById("result").textContent = data.error;
  }
});

// Check admin session
async function checkLogin() {
  if (location.pathname !== "/portal") return;

  const response = await fetch("/api/admin/status");
  const data = await response.json();

  if (!data.logged_in) {
    window.location.href = "/login";
  } else {
    loadOrganizations();
    loadMessages();
    loadDistributions();
  }
}

// Logout
async function logout() {
  await fetch("/api/admin/logout", { method: "POST" });
  window.location.href = "/login";
}

// Register organization
document
  .getElementById("organizationForm")
  ?.addEventListener("submit", async (e) => {
    e.preventDefault();

    const response = await fetch("/api/organizations", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        name: document.getElementById("orgName").value,
        organization_type: document.getElementById("orgType").value,
      }),
    });

    const data = await response.json();
    alert(data.message || data.error);
    loadOrganizations();
  });

// Upload video
document.getElementById("videoForm")?.addEventListener("submit", async (e) => {
  e.preventDefault();

  const response = await fetch("/api/videos", {
    method: "POST",
    body: new FormData(e.target),
  });

  const data = await response.json();
  alert(data.message || data.error);
});

// Create message
document
  .getElementById("messageForm")
  ?.addEventListener("submit", async (e) => {
    e.preventDefault();

    const response = await fetch("/api/messages", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        title: document.getElementById("msgTitle").value,
        content: document.getElementById("msgContent").value,
        language: document.getElementById("msgLanguage").value,
        category: document.getElementById("msgCategory").value,
        content_type: document.getElementById("msgType").value,
      }),
    });

    const data = await response.json();
    alert(data.message || data.error);
    loadMessages();
  });

// Load organizations
async function loadOrganizations() {
  const response = await fetch("/api/organizations");
  const data = await response.json();

  document.getElementById("organizations").innerHTML = data
    .map((o) => `<p>${o.name} - ${o.organization_type}</p>`)
    .join("");
}

// Load messages
async function loadMessages() {
  const response = await fetch("/api/messages");
  const data = await response.json();

  document.getElementById("messages").innerHTML = data
    .map(
      (m) =>
        `<p>${m.title} - ${m.language} - ${m.approved ? "Approved" : "Pending"}</p>`,
    )
    .join("");
}

// Load distributions
async function loadDistributions() {
  const response = await fetch("/api/message-distributions");
  const data = await response.json();

  document.getElementById("distributions").innerHTML = data
    .map((d) => `<p>Distribution #${d.id} - ${d.status} - ${d.channel}</p>`)
    .join("");
}

checkLogin();
