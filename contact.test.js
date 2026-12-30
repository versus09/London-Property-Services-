const test = require("node:test");
const assert = require("node:assert/strict");
const fs = require("node:fs");
const vm = require("node:vm");

function loadContactScript({ fetchImpl, form, turnstile }) {
  const listeners = {};
  const elements = {};
  const parent = {
    appendChild(element) {
      elements[element.id] = element;
    }
  };
  const formFrame = { parentElement: parent };
  const window = {
    addEventListener(name, callback) { listeners[name] = callback; },
    clearTimeout() {},
    setTimeout() { return 1; },
    turnstile,
    HubSpotFormsV4: {
      getFormFromEvent() { return form; }
    }
  };
  const document = {
    addEventListener() {},
    getElementById(id) { return elements[id] || null; },
    querySelector(selector) { return selector === ".hs-form-frame" ? formFrame : null; },
    createElement() {
      const attributes = {};
      return {
        style: {},
        setAttribute(name, value) { attributes[name] = value; },
        getAttribute(name) { return attributes[name]; }
      };
    },
    body: parent,
    head: parent
  };
  const source = fs.readFileSync("contact.js", "utf8");
  vm.runInNewContext(source, {
    window,
    document,
    fetch: fetchImpl,
    console,
    Promise,
    Set
  });
  return { listeners, elements };
}

test("HubSpot form and field read are captured synchronously during success event", () => {
  const calls = [];
  const form = {
    getFormId() {
      calls.push("getFormId");
      return "deca9d4f-46b5-4f3c-9c9f-74ec3c34306f";
    },
    getConversionId() {
      calls.push("getConversionId");
      return "conversion-123456";
    },
    getFormFieldValues() {
      calls.push("getFormFieldValues");
      return new Promise(() => {});
    }
  };
  const { listeners } = loadContactScript({
    form,
    fetchImpl: () => new Promise(() => {}),
    turnstile: undefined
  });

  const event = { valid: true };
  listeners["hs-form-event:on-submission:success"](event);
  event.valid = false;

  assert.deepEqual(calls, ["getFormId", "getConversionId", "getFormFieldValues"]);
});

test("visitor sees an accessible warning when CRM follow-up fails", async () => {
  let fetchCount = 0;
  let turnstileOptions;
  const form = {
    getFormId: () => "deca9d4f-46b5-4f3c-9c9f-74ec3c34306f",
    getConversionId: () => "conversion-123456",
    getFormFieldValues: () => Promise.resolve([{ name: "email", value: "visitor@example.com" }])
  };
  const turnstile = {
    render(_container, options) {
      turnstileOptions = options;
      return "widget-1";
    },
    execute() {
      turnstileOptions.callback("test-token");
    },
    reset() {}
  };
  const fetchImpl = async () => {
    fetchCount += 1;
    if (fetchCount === 1) {
      return { ok: true, json: async () => ({ sitekey: "public-test-key", action: "lps_enquiry" }) };
    }
    return { ok: false };
  };
  const { listeners, elements } = loadContactScript({ fetchImpl, form, turnstile });

  listeners["hs-form-event:on-submission:success"]({});
  await new Promise((resolve) => setImmediate(resolve));

  const status = elements["lps-submission-status"];
  assert.ok(status);
  assert.equal(status.getAttribute("role"), "alert");
  assert.equal(status.getAttribute("aria-live"), "assertive");
  assert.match(status.textContent, /could not complete the internal recording/i);
  assert.equal(fetchCount, 2);
});

test("visitor sees an accessible warning when HubSpot omits the conversion ID", () => {
  const form = {
    getFormId: () => "deca9d4f-46b5-4f3c-9c9f-74ec3c34306f",
    getConversionId: () => "",
    getFormFieldValues() {
      throw new Error("Fields should not be read without a conversion ID");
    }
  };
  const { listeners, elements } = loadContactScript({
    form,
    fetchImpl: () => {
      throw new Error("No network request should be made");
    },
    turnstile: undefined
  });

  listeners["hs-form-event:on-submission:success"]({});

  const status = elements["lps-submission-status"];
  assert.ok(status);
  assert.equal(status.getAttribute("role"), "alert");
  assert.match(status.textContent, /could not complete the internal recording/i);
});
