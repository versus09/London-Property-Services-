// HubSpot Forms V4 submission listener. The HubSpot form remains responsible for
// creating/updating the contact; this script only forwards the successful enquiry
// to the private intake backend after obtaining a fresh Cloudflare Turnstile token.
const targetFormId = "deca9d4f-46b5-4f3c-9c9f-74ec3c34306f";
const intakeBase = "https://lps-hubspot-intake.onrender.com";
const forwardedConversions = new Set();
let turnstileConfigPromise;
let turnstileScriptPromise;
let widgetId;
let activeTokenResolver;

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
    });
  }
  return turnstileScriptPromise;
}

async function getTurnstileToken() {
  if (!turnstileConfigPromise) {
    turnstileConfigPromise = fetch(`${intakeBase}/security-config`, { method: "GET" })
      .then((response) => {
        if (!response.ok) throw new Error("Anti-spam verification is not configured");
        return response.json();
      });
  }
  const config = await turnstileConfigPromise;
  await loadTurnstileScript();

  let container = document.getElementById("lps-turnstile-container");
  if (!container) {
    container = document.createElement("div");
    container.id = "lps-turnstile-container";
    container.setAttribute("aria-hidden", "true");
    container.style.position = "fixed";
    container.style.width = "1px";
    container.style.height = "1px";
    container.style.overflow = "hidden";
    container.style.opacity = "0";
    container.style.pointerEvents = "none";
    document.body.appendChild(container);
  }

  if (widgetId === undefined) {
    widgetId = window.turnstile.render(container, {
      sitekey: config.sitekey,
      action: config.action,
      execution: "execute",
      appearance: "execute",
      callback: (token) => {
        if (activeTokenResolver) {
          const resolve = activeTokenResolver;
          activeTokenResolver = undefined;
          resolve(token);
        }
      },
      "error-callback": () => {
        if (activeTokenResolver) {
          const reject = activeTokenResolver;
          activeTokenResolver = undefined;
          reject(new Error("Anti-spam verification failed"));
        }
      },
      "expired-callback": () => {
        if (activeTokenResolver) {
          const reject = activeTokenResolver;
          activeTokenResolver = undefined;
          reject(new Error("Anti-spam token expired"));
        }
      }
    });
  }

  return new Promise((resolve, reject) => {
    const resolveOnce = (token) => {
      window.clearTimeout(timeout);
      activeTokenResolver = undefined;
      resolve(token);
    };
    activeTokenResolver = resolveOnce;
    const timeout = window.setTimeout(() => {
      if (activeTokenResolver === resolveOnce) {
        activeTokenResolver = undefined;
        reject(new Error("Anti-spam verification timed out"));
      }
    }, 120000);
    window.turnstile.execute(widgetId);
  });
}

window.addEventListener("hs-form-event:on-submission:success", async (event) => {
  try {
    const form = window.HubSpotFormsV4?.getFormFromEvent(event);
    if (!form || form.getFormId() !== targetFormId) return;

    const conversionId = form.getConversionId();
    if (!conversionId || forwardedConversions.has(conversionId)) return;
    forwardedConversions.add(conversionId);

    const [fields, turnstileToken] = await Promise.all([
      form.getFormFieldValues(),
      getTurnstileToken()
    ]);
    const response = await fetch(`${intakeBase}/api/hubspot/form-submission`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ formId: targetFormId, conversionId, fields, turnstileToken })
    });
    if (!response.ok) {
      forwardedConversions.delete(conversionId);
      console.error("The enquiry was accepted by HubSpot, but the CRM follow-up could not be recorded.");
    } else {
      window.turnstile.reset(widgetId);
    }
  } catch (_) {
    // Do not expose visitor data or interfere with HubSpot's successful submission.
    // HubSpot has already accepted the form; the backend failure needs monitoring.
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
