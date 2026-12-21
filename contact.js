document.addEventListener("DOMContentLoaded", () => {
  const year = document.getElementById("year");
  if (year) year.textContent = new Date().getFullYear();

  const toggle = document.querySelector(".menu-toggle");
  const nav = document.getElementById("main-nav");
  if (toggle && nav) {
    toggle.addEventListener("click", () => {
      const open = nav.classList.toggle("open");
      toggle.setAttribute("aria-expanded", String(open));
    });
  }

  const form = document.getElementById("quote-form");
  if (!form) return;
  const status = document.getElementById("form-status");
  form.addEventListener("submit", (event) => {
    event.preventDefault();
    if (!form.reportValidity()) {
      status.textContent = "Please complete all required fields and enter a valid email address.";
      status.className = "form-status error";
      return;
    }
    const data = new FormData(form);
    const subject = `Quote enquiry – ${data.get("service")} – ${data.get("postcode")}`;
    const body = [
      `Name: ${data.get("name")}`,
      `Email: ${data.get("email")}`,
      `Phone: ${data.get("phone") || "Not provided"}`,
      `Enquiring as: ${data.get("clientType")}`,
      `Service: ${data.get("service")}`,
      `Postcode: ${data.get("postcode")}`,
      "",
      "Details:",
      data.get("details")
    ].join("\n");
    status.textContent = "The enquiry details have been prepared. Your email app will open; add the business email address before sending.";
    status.className = "form-status success";
    window.location.href = `mailto:?subject=${encodeURIComponent(subject)}&body=${encodeURIComponent(body)}`;
  });
});
