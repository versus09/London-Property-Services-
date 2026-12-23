// Register before the deferred HubSpot embed executes. HubSpot requires global form
// event listeners to be attached before the embed script emits its lifecycle events.
const targetFormId = "deca9d4f-46b5-4f3c-9c9f-74ec3c34306f";
const intakeEndpoint = "https://lps-hubspot-intake.onrender.com/api/hubspot/form-submission";
const forwardedConversions = new Set();

window.addEventListener("hs-form-event:on-submission:success", async (event) => {
  try {
    const form = window.HubSpotFormsV4?.getFormFromEvent(event);
    if (!form || form.getFormId() !== targetFormId) return;

    const conversionId = form.getConversionId();
    if (!conversionId || forwardedConversions.has(conversionId)) return;
    forwardedConversions.add(conversionId);

    const fields = await form.getFormFieldValues();
    const response = await fetch(intakeEndpoint, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ formId: targetFormId, conversionId, fields })
    });
    if (!response.ok) {
      forwardedConversions.delete(conversionId);
      console.error("The enquiry was accepted by HubSpot, but the CRM follow-up could not be recorded.");
    }
  } catch (_) {
    // Never interfere with HubSpot's own successful submission or expose visitor data in logs.
  }
});

document.addEventListener("DOMContentLoaded", () => {
  const year = document.getElementById("year");
  if (year) year.textContent = new Date().getFullYear();
  const toggle = document.querySelector(".menu-toggle");
  const nav = document.getElementById("main-nav");
  if (toggle && nav) toggle.addEventListener("click", () => {
    const open = nav.classList.toggle("open");
    toggle.setAttribute("aria-expanded", String(open));
  });
});
