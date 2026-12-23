document.addEventListener("DOMContentLoaded", () => {
  const year = document.getElementById("year");
  if (year) year.textContent = new Date().getFullYear();
  const toggle = document.querySelector(".menu-toggle");
  const nav = document.getElementById("main-nav");
  if (toggle && nav) toggle.addEventListener("click", () => {
    const open = nav.classList.toggle("open");
    toggle.setAttribute("aria-expanded", String(open));
  });
  const form = document.getElementById("quote-form");
  if (!form) return;
  const status = document.getElementById("form-status");
  const button = document.getElementById("submit-button");
  form.addEventListener("submit", async (event) => {
    event.preventDefault();
    if (!form.reportValidity()) return;
    const data = new FormData(form);
    const val = (key) => String(data.get(key) || "").trim();
    const enquiry = [
      "SERVICE ENQUIRY",
      "Service required: " + val("service"),
      "Customer type: " + val("clientType"),
      "Property type: " + (val("propertyType") || "Not provided"),
      "Property size: " + (val("propertySize") || "Not provided"),
      "Property postcode: " + val("postcode"),
      "Preferred date: " + (val("preferredDate") || "Not specified"),
      "Service frequency: " + (val("frequency") || "Not specified"),
      "", "Job description:", val("details")
    ].join("\n");
    const payload = {
      fields: [
        {name:"firstname",value:val("firstname")},
        {name:"lastname",value:val("lastname")},
        {name:"email",value:val("email")},
        {name:"phone",value:val("phone")},
        {name:"zip",value:val("postcode")},
        {name:"message",value:enquiry}
      ],
      context:{pageUri:window.location.href,pageName:"London Property Services - Request a Quote"}
    };
    button.disabled = true; button.textContent = "Sending…";
    status.textContent = ""; status.className = "form-status";
    try {
      const response = await fetch("https://api.hsforms.com/submissions/v3/integration/submit/150048872/deca9d4f-46b5-4f3c-9c9f-74ec3c34306f", {
        method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify(payload)
      });
      if (!response.ok) {
        let detail = "";
        try { const body = await response.json(); detail = body.message || ""; } catch (_) {}
        throw new Error(detail || "The form could not be submitted. Please try again.");
      }
      form.reset();
      status.textContent = "Thank you. Your quote request has been sent successfully. We’ll be in touch.";
      status.className = "form-status success";
    } catch (error) {
      status.textContent = error.message || "Something went wrong. Please try again.";
      status.className = "form-status error";
    } finally { button.disabled = false; button.textContent = "Send quote request"; }
  });
});