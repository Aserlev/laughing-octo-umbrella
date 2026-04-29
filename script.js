const revealItems = document.querySelectorAll(".reveal");
const isAuthenticated = document.body.dataset.authenticated === "1";

if (revealItems.length) {
  const observer = new IntersectionObserver(
    (entries) => {
      entries.forEach((entry) => {
        if (entry.isIntersecting) {
          entry.target.classList.add("active");
          observer.unobserve(entry.target);
        }
      });
    },
    { threshold: 0.18 }
  );
  revealItems.forEach((item) => observer.observe(item));
}

async function postJson(url, payload) {
  const response = await fetch(url, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload)
  });
  const data = await response.json().catch(() => ({ ok: false, message: "Unexpected response." }));
  return { response, data };
}

function setAuthNav() {
  const authNav = document.getElementById("authNavAction");
  if (!authNav) return;
  if (!isAuthenticated) return;
  authNav.textContent = "Logout";
  authNav.href = "#";
  authNav.addEventListener("click", async (event) => {
    event.preventDefault();
    await fetch("/logout", { method: "POST" });
    window.location.href = "/login";
  });
}

function initAuthPage() {
  const loginForm = document.getElementById("loginForm");
  const registerForm = document.getElementById("registerForm");
  const authMessage = document.getElementById("authMessage");
  const tabButtons = document.querySelectorAll(".tab-btn");
  if (!loginForm || !registerForm || !authMessage) return;

  tabButtons.forEach((button) => {
    button.addEventListener("click", () => {
      const isLogin = button.dataset.tab === "login";
      tabButtons.forEach((btn) => btn.classList.remove("active"));
      button.classList.add("active");
      loginForm.classList.toggle("hidden", !isLogin);
      registerForm.classList.toggle("hidden", isLogin);
      authMessage.textContent = "";
    });
  });

  registerForm.addEventListener("submit", async (event) => {
    event.preventDefault();
    const name = document.getElementById("registerName").value.trim();
    const email = document.getElementById("registerEmail").value.trim().toLowerCase();
    const password = document.getElementById("registerPassword").value;

    const { response, data } = await postJson("/register", { name, email, password });
    if (!response.ok) {
      authMessage.textContent = data.message || "Registration failed.";
      return;
    }
    authMessage.textContent = "Registered. Redirecting...";
    window.setTimeout(() => (window.location.href = "/progress"), 300);
  });

  loginForm.addEventListener("submit", async (event) => {
    event.preventDefault();
    const email = document.getElementById("loginEmail").value.trim().toLowerCase();
    const password = document.getElementById("loginPassword").value;
    const { response, data } = await postJson("/api/login", { email, password });
    if (!response.ok) {
      authMessage.textContent = data.message || "Login failed.";
      return;
    }
    authMessage.textContent = "Signed in. Redirecting...";
    window.setTimeout(() => (window.location.href = "/progress"), 250);
  });
}

async function initProgressPage() {
  const saveButton = document.getElementById("saveProgressBtn");
  const cards = document.querySelectorAll(".progress-card[data-key]");
  if (!saveButton || !cards.length) return;

  const progressMessage = document.getElementById("progressMessage");
  const response = await fetch("/api/progress");
  const payload = await response.json();
  if (!response.ok || !payload.ok) {
    window.location.href = "/login";
    return;
  }

  cards.forEach((card) => {
    const key = card.dataset.key;
    const input = card.querySelector(".progress-input");
    const bar = card.querySelector(".bar > span");
    const label = card.querySelector(".progress-value");
    const value = Number(payload.progress[key] ?? 0);
    input.value = value;
    bar.style.width = `${value}%`;
    label.textContent = `${value}%`;
    input.addEventListener("input", () => {
      const currentValue = Number(input.value);
      bar.style.width = `${currentValue}%`;
      label.textContent = `${currentValue}%`;
    });
  });

  saveButton.addEventListener("click", async () => {
    const updated = {};
    cards.forEach((card) => {
      const key = card.dataset.key;
      const input = card.querySelector(".progress-input");
      updated[key] = Number(input.value);
    });
    const { response: saveResponse, data } = await postJson("/api/progress", updated);
    if (!saveResponse.ok) {
      progressMessage.textContent = data.message || "Could not save progress.";
      return;
    }
    progressMessage.textContent = "Progress saved.";
  });
}

function initFinderFilters() {
  const subjectFilter = document.getElementById("subjectFilter");
  const gradeFilter = document.getElementById("gradeFilter");
  const formatFilter = document.getElementById("formatFilter");
  const cards = document.querySelectorAll("#olympiadCards .card");
  if (!cards.length || !subjectFilter || !gradeFilter || !formatFilter) return;

  const filterCards = () => {
    const subject = subjectFilter.value;
    const grade = gradeFilter.value;
    const format = formatFilter.value;
    cards.forEach((card) => {
      const subjectMatch = subject === "all" || card.dataset.subject === subject;
      const formatMatch = format === "all" || card.dataset.format === format;
      const gradeMatch = grade === "all" || card.dataset.grade.split(",").includes(grade);
      card.style.display = subjectMatch && formatMatch && gradeMatch ? "block" : "none";
    });
  };

  [subjectFilter, gradeFilter, formatFilter].forEach((el) => el.addEventListener("change", filterCards));
}

setAuthNav();
initAuthPage();
initProgressPage();
initFinderFilters();
