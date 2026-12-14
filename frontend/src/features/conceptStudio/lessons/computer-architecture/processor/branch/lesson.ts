import { branch } from "../../../../simulations/cycle";
import { CPU, OPEN, WIDE } from "../../../../engine/cameras";
import type { CutawaySpec } from "../../../../engine/cutaway";

export const branchLesson: CutawaySpec = {
  id: "arch-branch",
  choices: [
    {
      id: "guess",
      label: "How the guess compares with the branch",
      options: [
        { id: "right", label: "Guess was right" },
        { id: "wrong", label: "Guess was wrong" },
      ],
      defaultId: "wrong",
    },
  ],
  steps: [
    {
      id: "guess",
      title: "Guess and keep fetching",
      caption: "The core guesses that the branch is taken so the pipeline does not wait.",
      body: "The guessed instruction, TAKEN, enters the stages behind the branch.",
      camera: WIDE,
    },
    {
      id: "resolve",
      title: "The branch resolves",
      caption: "Execute learns whether the guess matched the branch.",
      body: "A right guess keeps TAKEN. A wrong guess means the other path, OTHER, was the one to run.",
      camera: OPEN,
    },
    {
      id: "flush",
      title: "Flush the wrong path",
      caption: "Instructions that followed a wrong guess leave the pipeline.",
      body: "They must not write registers. The core refills from the correct path.",
      camera: CPU,
    },
  ],
  checkpoint: {
    prompt: "The core guessed taken, but the branch was not taken. What happens to the guessed instruction?",
    options: ["It is flushed", "It writes its result", "The branch is ignored"],
    answer: 0,
    explain: "A wrong guess throws away the instructions that followed it. TAKEN is flushed, and fetch resumes at OTHER.",
  },
  present(choice) {
    const result = branch(choice.guess === "wrong");
    return {
      screen: {
        headline: result.flushed.length ? "flush" : "keep",
        value: result.next,
        foot: result.guess,
      },
      readouts: [
        { label: "Guess", value: result.guess },
        { label: "Next", value: result.next },
        { label: "Flushed", value: result.flushed[0] ?? "none" },
      ],
      note: result.flushed.length
        ? "The guess was taken and the branch was not. TAKEN is flushed before it can write, and fetch resumes at OTHER."
        : "The guess matches the branch, so TAKEN stays in the pipeline and nothing is flushed.",
      overlay: {
        focus: "branch",
        headline: result.flushed.length ? "Flush" : "Guess held",
        detail: result.flushed.length ? "TAKEN leaves the pipeline" : "TAKEN continues",
        rows: [
          { label: "Next", value: result.next, hot: true },
          { label: "Flushed", value: result.flushed[0] ?? "none" },
        ],
      },
    };
  },
};
