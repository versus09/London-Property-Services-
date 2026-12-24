const test = require("node:test");
const assert = require("node:assert/strict");
const fs = require("node:fs");
const vm = require("node:vm");

test("HubSpot form and field read are captured synchronously during success event", () => {
  const listeners = {};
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
  const window = {
    addEventListener(name, callback) { listeners[name] = callback; },
    HubSpotFormsV4: {
      getFormFromEvent(event) {
        calls.push("getFormFromEvent");
        assert.equal(event.valid, true);
        return form;
      }
    }
  };
  const document = {
    addEventListener() {},
    getElementById() { return null; },
    querySelector() { return null; },
    createElement() { return {}; },
    body: { appendChild() {} },
    head: { appendChild() {} }
  };
  const source = fs.readFileSync("contact.js", "utf8");
  vm.runInNewContext(source, {
    window,
    document,
    fetch: () => new Promise(() => {}),
    console,
    Promise,
    Set
  });

  const event = { valid: true };
  listeners["hs-form-event:on-submission:success"](event);
  event.valid = false;

  assert.deepEqual(calls, [
    "getFormFromEvent",
    "getFormId",
    "getConversionId",
    "getFormFieldValues"
  ]);
});
