/** Rules of the setup wizard that the screen applies while the administrator types. */
import type { SetupQuestion, SetupState } from "../api/types";

export type Answers = Record<string, unknown>;

/**
 * Is `question` asked? `show_if` names earlier answers as "step.question"; an answer in
 * the step being edited is read from `answers`, one from an earlier step from `state`.
 */
export function isVisible(question: SetupQuestion, stepKey: string, answers: Answers, state: SetupState): boolean {
  return Object.entries(question.show_if ?? {}).every(([key, allowed]) => {
    const [step, name] = key.split(".");
    const value = step === stepKey ? answers[name] : state.steps.find((s) => s.key === step)?.answers[name];
    return allowed.includes(value);
  });
}
