// HubSpot Forms V4 submission listener. The HubSpot form remains responsible for
// creating/updating the contact; this script only forwards the successful enquiry
// to the private intake backend after obtaining a fresh Cloudflare Turnstile token.
const targetFormId = "deca9d4f-46b5-4f3c-9c9f-74ec3c34306f";
const intakeBase = "https://lps-hubspot-intake.onrender.com";
const forwardedConversions = new Set();
let turnstileConfigPromise;
let turnstileScriptPromise;
let widgetId;
let activeTokenHandlers;
let submissionQueue = Promise.resolve();

function showSubmissionStatus(message, isError = false) {
  let status = document.getElementById("lps-submission-status");
  if (!status) {
    status = document.createElement("p");
    status.id = "lps-submission-status";
    status.style.marginTop = "12px";
    const formFrame = document.querySelector(".hs-form-frame");
    (formFrame ? formFrame.parentElement : document.body).appendChild(status);
  }
  status.setAttribute("role", isError ? "alert" : "status");
  status.setAttribute("aria-live", isError ? "assertive" : "polite");
  status.textContent = message;
}

function showFollowUpFailure() {
  showSubmissionStatus(
    "Your form was submitted, but we could not complete the internal recording of your enquiry. Please contact us before assuming any work has been scheduled.",
    true
  );
}

function loadTurnstileScript() {
  if (window.turnstile) return Promise.resolve();
  if (!turnstileScriptPromise) {
    turnstileScriptPromise = new Promise((resolve, reject) => {
      const script = document.createElement("script");
      script.src = "https://challenges.cloudflare.com/turnstile/v0/api.js?render=explicit";
      script.async = true;
      script.defer = true;
      script.onload = resolve;
      script.onerror = () => reject(new Error("Turnstile could not be loaded"));
      document.head.appendChild(script);
    }).catch((error) => {
      turnstileScriptPromise = undefined;
      throw error;
    });
  }
  return turnstileScriptPromise;
}

async function requestTurnstileToken() {
  if (!turnstileConfigPromise) {
    turnstileConfigPromise = fetch(`${intakeBase}/security-config`, { method: "GET" })
      .then((response) => {
        if (!response.ok) throw new Error("Anti-spam verification is not configured");
        return response.json();
      })
      .catch((error) => {
        turnstileConfigPromise = undefined;
        throw error;
      });
  }
  const config = await turnstileConfigPromise;
  await loadTurnstileScript();

  let container = document.getElementById("lps-turnstile-container");
  if (!container) {
    container = document.createElement("div");
    container.id = "lps-turnstile-container";
    container.setAttribute("aria-label", "Spam protection verification");
    container.style.marginTop = "12px";
    const formFrame = document.querySelector(".hs-form-frame");
    (formFrame ? formFrame.parentElement : document.body).appendChild(container);
  }

  if (widgetId === undefined) {
    widgetId = window.turnstile.render(container, {
      sitekey: config.sitekey,
      action: config.action,
      execution: "execute",
      appearance: "interaction-only",
      callback: (token) => {
        if (activeTokenHandlers) {
          const handlers = activeTokenHandlers;
          activeTokenHandlers = undefined;
          window.clearTimeout(handlers.timeout);
          handlers.resolve(token);
        }
      },
      "error-callback": () => {
        if (activeTokenHandlers) {
          const handlers = activeTokenHandlers;
          activeTokenHandlers = undefined;
          window.clearTimeout(handlers.timeout);
          handlers.reject(new Error("Anti-spam verification failed"));
        }
      },
      "expired-callback": () => {
        if (activeTokenHandlers) {
          const handlers = activeTokenHandlers;
          activeTokenHandlers = undefined;
          window.clearTimeout(handlers.timeout);
          handlers.reject(new Error("Anti-spam token expired"));
        }
      }
    });
  }

  return new Promise((resolve, reject) => {
    const timeout = window.setTimeout(() => {
      if (activeTokenHandlers?.timeout === timeout) {
        activeTokenHandlers = undefined;
        reject(new Error("Anti-spam verification timed out"));
      }
    }, 120000);
    activeTokenHandlers = { resolve, reject, timeout };
    window.turnstile.execute(widgetId);
  });
}

function getTurnstileToken() {
  return requestTurnstileToken();
}

async function forwardSuccessfulSubmission(form, conversionId, fieldsPromise) {
  let shouldResetTurnstile = false;
  try {
    if (!form || !conversionId || forwardedConversions.has(conversionId)) return;
    // Reserve the conversion while its asynchronous forwarding is in progress.
    forwardedConversions.add(conversionId);
    shouldResetTurnstile = true;

    const [fields, turnstileToken] = await Promise.all([
      fieldsPromise,
      getTurnstileToken()
    ]);
    const response = await fetch(`${intakeBase}/api/hubspot/form-submission`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ formId: targetFormId, conversionId, fields, turnstileToken })
    });
    if (!response.ok) {
      forwardedConversions.delete(conversionId);
      showFollowUpFailure();
      console.error("The enquiry was accepted by HubSpot, but the CRM follow-up could not be recorded.");
      return;
    }

    const result = await response.json();
    if (result?.status !== "ok") {
      forwardedConversions.delete(conversionId);
      showSubmissionStatus(
        "Your form was submitted, but we could not confirm the internal recording of your enquiry. Please contact us before assuming any work has been scheduled.",
        true
      );
      return;
    }
    showSubmissionStatus("Thank you. Your enquiry has been received.");
  } catch (_) {
    // Allow a later retry if token acquisition or the backend request failed.
    if (conversionId) forwardedConversions.delete(conversionId);
    showFollowUpFailure();
    // Do not expose visitor data or interfere with HubSpot's successful submission.
  } finally {
    // Turnstile tokens are single-use. Reset after every attempt so a retry
    // obtains a fresh token even if Siteverify consumed the previous one.
    if (shouldResetTurnstile && widgetId !== undefined && window.turnstile) {
      try {
        window.turnstile.reset(widgetId);
      } catch (_) {
        console.error("Turnstile widget could not be reset.");
      }
    }
  }
}

window.addEventListener("hs-form-event:on-submission:success", (event) => {
  // HubSpot's event object may be transient: resolve the form, conversion ID and
  // start reading its fields synchronously while the event is being dispatched.
  let form;
  let conversionId;
  let fieldsPromise;
  let isTargetForm = false;
  try {
    form = window.HubSpotFormsV4?.getFormFromEvent(event);
    if (!form || form.getFormId() !== targetFormId) return;
    isTargetForm = true;
    conversionId = form.getConversionId();
    if (!conversionId) {
      showFollowUpFailure();
      return;
    }
    fieldsPromise = Promise.resolve(form.getFormFieldValues());
  } catch (_) {
    if (isTargetForm) showFollowUpFailure();
    return;
  }

  // Serialize the complete Turnstile + backend transaction, but retain the
  // already-started field read so it does not depend on a later event lookup.
  const task = submissionQueue.then(() =>
    forwardSuccessfulSubmission(form, conversionId, fieldsPromise));
  submissionQueue = task.catch(() => {});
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
