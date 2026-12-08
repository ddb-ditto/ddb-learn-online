/**
 * The recall drill: type the answer, press Check, see how it went.
 *
 * It reuses `marking.ts` rather than comparing strings itself, so science is
 * marked the way French is: strict about spelling, forgiving of a curly
 * apostrophe. That matters here — half the point of the sheet is spelling
 * *effervescence* and *irreversible*, and the syllable column on the card is
 * the teacher's own aid for exactly that.
 *
 * Nothing is stored. Same rule as the rest of the site: the score lives on
 * the page and dies with the tab.
 */
import { diff, isCorrect, NEAR_ENOUGH, similarity } from "./marking";

const esc = (s: string): string =>
  s.replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;");

for (const li of document.querySelectorAll<HTMLElement>("[data-recall] li")) {
  const input = li.querySelector<HTMLInputElement>("input[data-answer]");
  const button = li.querySelector<HTMLButtonElement>(".rcheck");
  const said = li.querySelector<HTMLElement>(".rsaid");
  if (!input || !button || !said) continue;

  const expected = input.dataset.answer ?? "";
  /**
   * Spellings that are also right. The card shows `expected`, which is what
   * he should learn; these are marked right as well rather than wrong,
   * because where two spellings are both correct the drill is not the place
   * to pick a fight about it. JSON rather than a separator, so an answer
   * containing the separator can never split itself in half.
   */
  let also: string[] = [];
  try {
    const raw: unknown = JSON.parse(input.dataset.also || "[]");
    if (Array.isArray(raw)) also = raw.filter((x): x is string => typeof x === "string");
  } catch { /* a malformed attribute marks on the main answer alone */ }

  /** Empty is allowed through, for the reason the run page allows it: a
   *  learner who does not know it yet needs to be shown, not stopped. */
  const relabel = (): void => {
    button.textContent = input.value.trim() ? "Check" : "Show me";
  };

  const submit = (): void => {
    const typed = input.value.trim();
    const right = typed !== ""
      && [expected, ...also].some((a) => isCorrect(typed, a));
    input.disabled = true;
    button.remove();
    // A blank is not wrong, it is "not yet", so it is not painted red.
    if (typed) input.classList.add(right ? "right" : "wrong");

    if (right) {
      said.innerHTML = `<span class="rlead">Yes</span> ${esc(expected)}`;
    } else if (typed && similarity(typed, expected) >= NEAR_ENOUGH) {
      // Close enough that marking the difference points at something — which
      // on this sheet is usually one letter of a long word.
      const marks = diff(typed, expected)
        .map((r) => (r.same ? esc(r.text) : `<mark>${esc(r.text)}</mark>`)).join("");
      said.innerHTML = `<span class="rlead">Nearly</span> ${marks}`;
    } else {
      said.innerHTML = `<span class="rlead">It is</span> ${esc(expected)}`;
    }
    said.hidden = false;
  };

  button.addEventListener("click", submit);
  input.addEventListener("input", relabel);
  input.addEventListener("keydown", (e) => { if (e.key === "Enter") submit(); });
  relabel();
}
