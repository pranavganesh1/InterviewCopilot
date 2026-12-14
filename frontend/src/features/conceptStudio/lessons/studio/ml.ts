import { choice, lesson, view } from "./helpers";
import type { StudioSpec } from "../../engine/studio";

export const mlLessons: StudioSpec[] = [
  lesson(
    "ml-step",
    "Take one gradient step on a batch.",
    "model",
    [
      ["real", "Real world", "Where one training step shows up", "A concrete product moment that needs one training step.", "Teams hit this when users or jobs depend on correct one training step behavior under load and failure.", "The scene cast for one training step."],
      ["why", "Why", "Why one training step exists", "Take one gradient step on a batch.", "Without a clear approach, systems guess, block, or lose data. One training step names the mechanism that removes that guesswork.", "The labeled mechanism."],
      ["how", "How", "How one training step works", "Follow the internal steps that implement one training step.", "Inputs enter, state updates, and outputs leave along a defined path. Changing the control below should change what you see.", "Moving token / active node."],
      ["fail", "Failure", "When one training step goes wrong", "Stress the batch control and watch the failure mode.", "Real systems surface timeouts, contention, skew, or wrong answers. Name the failure before you paper over it.", "Dimmed or alternate path."],
      ["practice", "Practice", "Check your model of one training step", "Answer from the mechanism, not the UI chrome.", "If you can explain the worked path and one failure, you can reuse one training step in design interviews and on-call.", "Checkpoint."],
    ],
    [choice("mode", "Batch", [["small", "8"], ["large", "32"]], "small")],
    {
      prompt: "Training step updates:",
      options: ["Only the dataset labels", "Model parameters via gradients", "DNS TTLs"],
      answer: 1,
      explain: "Forward, loss, backward, apply.",
    },
    (choiceMap, step, progress) =>
      view(
        choiceMap.mode
          ? `Mode ${choiceMap.mode} · step ${step + 1} · p=${progress.toFixed(2)}`
          : `Step ${step + 1}`,
        [
          ["Step", String(step + 1)],
          ["Mode", String(choiceMap.mode ?? "small")],
          ["Progress", progress.toFixed(2)],
        ],
        {
          title: "One training step",
          focus: choiceMap.mode ?? "small",
          hop: step,
          packet: "One training step",
          caption: "Take one gradient step on a batch.",
          detail: `Interactive control: Batch.`,
          kind: "step",
          cells: ["A", "B", "C", "D"],
          pages: 4,
          replicas: 3,
          nodes: ["Client", "API", "Cache", "DB"],
          stages: ["Edit", "Review", "CI", "Deploy"],
          loss: Math.max(0.05, 1 - progress),
        },
        ["Forward", "Loss", "Parameter update"],
      ),
    ["Forward", "Loss", "Parameter update"],
  ),
  lesson(
    "ml-holdout",
    "Keep data you never train on for honesty.",
    "model",
    [
      ["real", "Real world", "Where held-out set shows up", "A concrete product moment that needs held-out set.", "Teams hit this when users or jobs depend on correct held-out set behavior under load and failure.", "The scene cast for held-out set."],
      ["why", "Why", "Why held-out set exists", "Keep data you never train on for honesty.", "Without a clear approach, systems guess, block, or lose data. Held-out set names the mechanism that removes that guesswork.", "The labeled mechanism."],
      ["how", "How", "How held-out set works", "Follow the internal steps that implement held-out set.", "Inputs enter, state updates, and outputs leave along a defined path. Changing the control below should change what you see.", "Moving token / active node."],
      ["fail", "Failure", "When held-out set goes wrong", "Stress the split control and watch the failure mode.", "Real systems surface timeouts, contention, skew, or wrong answers. Name the failure before you paper over it.", "Dimmed or alternate path."],
      ["practice", "Practice", "Check your model of held-out set", "Answer from the mechanism, not the UI chrome.", "If you can explain the worked path and one failure, you can reuse held-out set in design interviews and on-call.", "Checkpoint."],
    ],
    [choice("mode", "Split", [["80", "80/20"], ["90", "90/10"]], "80")],
    {
      prompt: "Holdout exists to:",
      options: ["Speed up GPUs", "Estimate generalization", "Store checkpoints"],
      answer: 1,
      explain: "Never fit on the test slice.",
    },
    (choiceMap, step, progress) =>
      view(
        choiceMap.mode
          ? `Mode ${choiceMap.mode} · step ${step + 1} · p=${progress.toFixed(2)}`
          : `Step ${step + 1}`,
        [
          ["Step", String(step + 1)],
          ["Mode", String(choiceMap.mode ?? "80")],
          ["Progress", progress.toFixed(2)],
        ],
        {
          title: "Held-out set",
          focus: choiceMap.mode ?? "80",
          hop: step,
          packet: "Held-out set",
          caption: "Keep data you never train on for honesty.",
          detail: `Interactive control: Split.`,
          kind: "holdout",
          cells: ["A", "B", "C", "D"],
          pages: 4,
          replicas: 3,
          nodes: ["Client", "API", "Cache", "DB"],
          stages: ["Edit", "Review", "CI", "Deploy"],
          loss: Math.max(0.05, 1 - progress),
        },
        ["Train vs holdout", "Leakage", "Honest metrics"],
      ),
    ["Train vs holdout", "Leakage", "Honest metrics"],
  ),
  lesson(
    "ml-overfit",
    "Memorizing train data hurts unseen data.",
    "model",
    [
      ["real", "Real world", "Where overfitting shows up", "A concrete product moment that needs overfitting.", "Teams hit this when users or jobs depend on correct overfitting behavior under load and failure.", "The scene cast for overfitting."],
      ["why", "Why", "Why overfitting exists", "Memorizing train data hurts unseen data.", "Without a clear approach, systems guess, block, or lose data. Overfitting names the mechanism that removes that guesswork.", "The labeled mechanism."],
      ["how", "How", "How overfitting works", "Follow the internal steps that implement overfitting.", "Inputs enter, state updates, and outputs leave along a defined path. Changing the control below should change what you see.", "Moving token / active node."],
      ["fail", "Failure", "When overfitting goes wrong", "Stress the regularize control and watch the failure mode.", "Real systems surface timeouts, contention, skew, or wrong answers. Name the failure before you paper over it.", "Dimmed or alternate path."],
      ["practice", "Practice", "Check your model of overfitting", "Answer from the mechanism, not the UI chrome.", "If you can explain the worked path and one failure, you can reuse overfitting in design interviews and on-call.", "Checkpoint."],
    ],
    [choice("mode", "Regularize", [["none", "None"], ["l2", "L2"]], "none")],
    {
      prompt: "Overfit symptom:",
      options: ["Train↑ val↓", "Both rise equally", "Only GPU heat"],
      answer: 0,
      explain: "Gap between train and validation.",
    },
    (choiceMap, step, progress) =>
      view(
        choiceMap.mode
          ? `Mode ${choiceMap.mode} · step ${step + 1} · p=${progress.toFixed(2)}`
          : `Step ${step + 1}`,
        [
          ["Step", String(step + 1)],
          ["Mode", String(choiceMap.mode ?? "none")],
          ["Progress", progress.toFixed(2)],
        ],
        {
          title: "Overfitting",
          focus: choiceMap.mode ?? "none",
          hop: step,
          packet: "Overfitting",
          caption: "Memorizing train data hurts unseen data.",
          detail: `Interactive control: Regularize.`,
          kind: "overfit",
          cells: ["A", "B", "C", "D"],
          pages: 4,
          replicas: 3,
          nodes: ["Client", "API", "Cache", "DB"],
          stages: ["Edit", "Review", "CI", "Deploy"],
          loss: Math.max(0.05, 1 - progress),
        },
        ["Memorization", "Validation gap", "Regularization"],
      ),
    ["Memorization", "Validation gap", "Regularization"],
  ),
  lesson(
    "ml-features",
    "Turn raw inputs into model-ready signals.",
    "model",
    [
      ["real", "Real world", "Where features shows up", "A concrete product moment that needs features.", "Teams hit this when users or jobs depend on correct features behavior under load and failure.", "The scene cast for features."],
      ["why", "Why", "Why features exists", "Turn raw inputs into model-ready signals.", "Without a clear approach, systems guess, block, or lose data. Features names the mechanism that removes that guesswork.", "The labeled mechanism."],
      ["how", "How", "How features works", "Follow the internal steps that implement features.", "Inputs enter, state updates, and outputs leave along a defined path. Changing the control below should change what you see.", "Moving token / active node."],
      ["fail", "Failure", "When features goes wrong", "Stress the source control and watch the failure mode.", "Real systems surface timeouts, contention, skew, or wrong answers. Name the failure before you paper over it.", "Dimmed or alternate path."],
      ["practice", "Practice", "Check your model of features", "Answer from the mechanism, not the UI chrome.", "If you can explain the worked path and one failure, you can reuse features in design interviews and on-call.", "Checkpoint."],
    ],
    [choice("mode", "Source", [["text", "Text"], ["pixels", "Pixels"]], "text")],
    {
      prompt: "Features are:",
      options: ["Always the labels", "Measured inputs to the model", "Only loss values"],
      answer: 1,
      explain: "Choose signals that carry signal.",
    },
    (choiceMap, step, progress) =>
      view(
        choiceMap.mode
          ? `Mode ${choiceMap.mode} · step ${step + 1} · p=${progress.toFixed(2)}`
          : `Step ${step + 1}`,
        [
          ["Step", String(step + 1)],
          ["Mode", String(choiceMap.mode ?? "text")],
          ["Progress", progress.toFixed(2)],
        ],
        {
          title: "Features",
          focus: choiceMap.mode ?? "text",
          hop: step,
          packet: "Features",
          caption: "Turn raw inputs into model-ready signals.",
          detail: `Interactive control: Source.`,
          kind: "features",
          cells: ["A", "B", "C", "D"],
          pages: 4,
          replicas: 3,
          nodes: ["Client", "API", "Cache", "DB"],
          stages: ["Edit", "Review", "CI", "Deploy"],
          loss: Math.max(0.05, 1 - progress),
        },
        ["Representation", "Scaling", "Leakage risk"],
      ),
    ["Representation", "Scaling", "Leakage risk"],
  ),
  lesson(
    "ml-threshold",
    "Map a score to a yes/no decision.",
    "model",
    [
      ["real", "Real world", "Where threshold shows up", "A concrete product moment that needs threshold.", "Teams hit this when users or jobs depend on correct threshold behavior under load and failure.", "The scene cast for threshold."],
      ["why", "Why", "Why threshold exists", "Map a score to a yes/no decision.", "Without a clear approach, systems guess, block, or lose data. Threshold names the mechanism that removes that guesswork.", "The labeled mechanism."],
      ["how", "How", "How threshold works", "Follow the internal steps that implement threshold.", "Inputs enter, state updates, and outputs leave along a defined path. Changing the control below should change what you see.", "Moving token / active node."],
      ["fail", "Failure", "When threshold goes wrong", "Stress the threshold control and watch the failure mode.", "Real systems surface timeouts, contention, skew, or wrong answers. Name the failure before you paper over it.", "Dimmed or alternate path."],
      ["practice", "Practice", "Check your model of threshold", "Answer from the mechanism, not the UI chrome.", "If you can explain the worked path and one failure, you can reuse threshold in design interviews and on-call.", "Checkpoint."],
    ],
    [choice("mode", "Threshold", [["0.3", "0.3"], ["0.7", "0.7"]], "0.5")],
    {
      prompt: "Raising threshold usually:",
      options: ["Increases precision, may drop recall", "Always improves both", "Removes training"],
      answer: 0,
      explain: "Trade precision vs recall.",
    },
    (choiceMap, step, progress) =>
      view(
        choiceMap.mode
          ? `Mode ${choiceMap.mode} · step ${step + 1} · p=${progress.toFixed(2)}`
          : `Step ${step + 1}`,
        [
          ["Step", String(step + 1)],
          ["Mode", String(choiceMap.mode ?? "0.5")],
          ["Progress", progress.toFixed(2)],
        ],
        {
          title: "Threshold",
          focus: choiceMap.mode ?? "0.5",
          hop: step,
          packet: "Threshold",
          caption: "Map a score to a yes/no decision.",
          detail: `Interactive control: Threshold.`,
          kind: "threshold",
          cells: ["A", "B", "C", "D"],
          pages: 4,
          replicas: 3,
          nodes: ["Client", "API", "Cache", "DB"],
          stages: ["Edit", "Review", "CI", "Deploy"],
          loss: Math.max(0.05, 1 - progress),
        },
        ["Score", "Decision", "Error trade-off"],
      ),
    ["Score", "Decision", "Error trade-off"],
  ),
  lesson(
    "ml-forward",
    "Push inputs through layers to a prediction.",
    "model",
    [
      ["real", "Real world", "Where forward pass shows up", "A concrete product moment that needs forward pass.", "Teams hit this when users or jobs depend on correct forward pass behavior under load and failure.", "The scene cast for forward pass."],
      ["why", "Why", "Why forward pass exists", "Push inputs through layers to a prediction.", "Without a clear approach, systems guess, block, or lose data. Forward pass names the mechanism that removes that guesswork.", "The labeled mechanism."],
      ["how", "How", "How forward pass works", "Follow the internal steps that implement forward pass.", "Inputs enter, state updates, and outputs leave along a defined path. Changing the control below should change what you see.", "Moving token / active node."],
      ["fail", "Failure", "When forward pass goes wrong", "Stress the depth control and watch the failure mode.", "Real systems surface timeouts, contention, skew, or wrong answers. Name the failure before you paper over it.", "Dimmed or alternate path."],
      ["practice", "Practice", "Check your model of forward pass", "Answer from the mechanism, not the UI chrome.", "If you can explain the worked path and one failure, you can reuse forward pass in design interviews and on-call.", "Checkpoint."],
    ],
    [choice("mode", "Depth", [["shallow", "2 layers"], ["deep", "4 layers"]], "shallow")],
    {
      prompt: "Forward pass computes:",
      options: ["Gradients first", "Activations then output", "Only the loss"],
      answer: 1,
      explain: "Weights transform activations forward.",
    },
    (choiceMap, step, progress) =>
      view(
        choiceMap.mode
          ? `Mode ${choiceMap.mode} · step ${step + 1} · p=${progress.toFixed(2)}`
          : `Step ${step + 1}`,
        [
          ["Step", String(step + 1)],
          ["Mode", String(choiceMap.mode ?? "shallow")],
          ["Progress", progress.toFixed(2)],
        ],
        {
          title: "Forward pass",
          focus: choiceMap.mode ?? "shallow",
          hop: step,
          packet: "Forward pass",
          caption: "Push inputs through layers to a prediction.",
          detail: `Interactive control: Depth.`,
          kind: "forward",
          cells: ["A", "B", "C", "D"],
          pages: 4,
          replicas: 3,
          nodes: ["Client", "API", "Cache", "DB"],
          stages: ["Edit", "Review", "CI", "Deploy"],
          loss: Math.max(0.05, 1 - progress),
        },
        ["Layers", "Activations", "Prediction"],
      ),
    ["Layers", "Activations", "Prediction"],
  ),
  lesson(
    "ml-backward",
    "Send error signals to update weights.",
    "model",
    [
      ["real", "Real world", "Where one backward step shows up", "A concrete product moment that needs one backward step.", "Teams hit this when users or jobs depend on correct one backward step behavior under load and failure.", "The scene cast for one backward step."],
      ["why", "Why", "Why one backward step exists", "Send error signals to update weights.", "Without a clear approach, systems guess, block, or lose data. One backward step names the mechanism that removes that guesswork.", "The labeled mechanism."],
      ["how", "How", "How one backward step works", "Follow the internal steps that implement one backward step.", "Inputs enter, state updates, and outputs leave along a defined path. Changing the control below should change what you see.", "Moving token / active node."],
      ["fail", "Failure", "When one backward step goes wrong", "Stress the lr control and watch the failure mode.", "Real systems surface timeouts, contention, skew, or wrong answers. Name the failure before you paper over it.", "Dimmed or alternate path."],
      ["practice", "Practice", "Check your model of one backward step", "Answer from the mechanism, not the UI chrome.", "If you can explain the worked path and one failure, you can reuse one backward step in design interviews and on-call.", "Checkpoint."],
    ],
    [choice("mode", "LR", [["low", "1e-3"], ["high", "1e-1"]], "low")],
    {
      prompt: "Backprop provides:",
      options: ["Random labels", "Gradients w.r.t. parameters", "SQL plans"],
      answer: 1,
      explain: "Chain rule through the graph.",
    },
    (choiceMap, step, progress) =>
      view(
        choiceMap.mode
          ? `Mode ${choiceMap.mode} · step ${step + 1} · p=${progress.toFixed(2)}`
          : `Step ${step + 1}`,
        [
          ["Step", String(step + 1)],
          ["Mode", String(choiceMap.mode ?? "low")],
          ["Progress", progress.toFixed(2)],
        ],
        {
          title: "One backward step",
          focus: choiceMap.mode ?? "low",
          hop: step,
          packet: "One backward step",
          caption: "Send error signals to update weights.",
          detail: `Interactive control: LR.`,
          kind: "backward",
          cells: ["A", "B", "C", "D"],
          pages: 4,
          replicas: 3,
          nodes: ["Client", "API", "Cache", "DB"],
          stages: ["Edit", "Review", "CI", "Deploy"],
          loss: Math.max(0.05, 1 - progress),
        },
        ["Gradients", "Chain rule", "Step size"],
      ),
    ["Gradients", "Chain rule", "Step size"],
  ),
  lesson(
    "ml-neighbors",
    "Predict from nearby labeled examples.",
    "model",
    [
      ["real", "Real world", "Where neighbors shows up", "A concrete product moment that needs neighbors.", "Teams hit this when users or jobs depend on correct neighbors behavior under load and failure.", "The scene cast for neighbors."],
      ["why", "Why", "Why neighbors exists", "Predict from nearby labeled examples.", "Without a clear approach, systems guess, block, or lose data. Neighbors names the mechanism that removes that guesswork.", "The labeled mechanism."],
      ["how", "How", "How neighbors works", "Follow the internal steps that implement neighbors.", "Inputs enter, state updates, and outputs leave along a defined path. Changing the control below should change what you see.", "Moving token / active node."],
      ["fail", "Failure", "When neighbors goes wrong", "Stress the k control and watch the failure mode.", "Real systems surface timeouts, contention, skew, or wrong answers. Name the failure before you paper over it.", "Dimmed or alternate path."],
      ["practice", "Practice", "Check your model of neighbors", "Answer from the mechanism, not the UI chrome.", "If you can explain the worked path and one failure, you can reuse neighbors in design interviews and on-call.", "Checkpoint."],
    ],
    [choice("mode", "k", [["3", "k=3"], ["7", "k=7"]], "3")],
    {
      prompt: "k-NN needs:",
      options: ["A neural net always", "A distance and labeled neighbors", "A compiler"],
      answer: 1,
      explain: "Vote or average among k nearest.",
    },
    (choiceMap, step, progress) =>
      view(
        choiceMap.mode
          ? `Mode ${choiceMap.mode} · step ${step + 1} · p=${progress.toFixed(2)}`
          : `Step ${step + 1}`,
        [
          ["Step", String(step + 1)],
          ["Mode", String(choiceMap.mode ?? "3")],
          ["Progress", progress.toFixed(2)],
        ],
        {
          title: "Neighbors",
          focus: choiceMap.mode ?? "3",
          hop: step,
          packet: "Neighbors",
          caption: "Predict from nearby labeled examples.",
          detail: `Interactive control: k.`,
          kind: "neighbors",
          cells: ["A", "B", "C", "D"],
          pages: 4,
          replicas: 3,
          nodes: ["Client", "API", "Cache", "DB"],
          stages: ["Edit", "Review", "CI", "Deploy"],
          loss: Math.max(0.05, 1 - progress),
        },
        ["Distance", "k", "Lazy learning"],
      ),
    ["Distance", "k", "Lazy learning"],
  ),
  lesson(
    "ml-serve",
    "Ship a frozen artifact to answer live traffic.",
    "model",
    [
      ["real", "Real world", "Where train and serve shows up", "A concrete product moment that needs train and serve.", "Teams hit this when users or jobs depend on correct train and serve behavior under load and failure.", "The scene cast for train and serve."],
      ["why", "Why", "Why train and serve exists", "Ship a frozen artifact to answer live traffic.", "Without a clear approach, systems guess, block, or lose data. Train and serve names the mechanism that removes that guesswork.", "The labeled mechanism."],
      ["how", "How", "How train and serve works", "Follow the internal steps that implement train and serve.", "Inputs enter, state updates, and outputs leave along a defined path. Changing the control below should change what you see.", "Moving token / active node."],
      ["fail", "Failure", "When train and serve goes wrong", "Stress the mode control and watch the failure mode.", "Real systems surface timeouts, contention, skew, or wrong answers. Name the failure before you paper over it.", "Dimmed or alternate path."],
      ["practice", "Practice", "Check your model of train and serve", "Answer from the mechanism, not the UI chrome.", "If you can explain the worked path and one failure, you can reuse train and serve in design interviews and on-call.", "Checkpoint."],
    ],
    [choice("mode", "Mode", [["batch", "Batch"], ["online", "Online"]], "online")],
    {
      prompt: "Serving uses:",
      options: ["The training cluster always", "A saved model artifact", "Raw unlabeled logs only"],
      answer: 1,
      explain: "Train offline; predict online.",
    },
    (choiceMap, step, progress) =>
      view(
        choiceMap.mode
          ? `Mode ${choiceMap.mode} · step ${step + 1} · p=${progress.toFixed(2)}`
          : `Step ${step + 1}`,
        [
          ["Step", String(step + 1)],
          ["Mode", String(choiceMap.mode ?? "online")],
          ["Progress", progress.toFixed(2)],
        ],
        {
          title: "Train and serve",
          focus: choiceMap.mode ?? "online",
          hop: step,
          packet: "Train and serve",
          caption: "Ship a frozen artifact to answer live traffic.",
          detail: `Interactive control: Mode.`,
          kind: "serve",
          cells: ["A", "B", "C", "D"],
          pages: 4,
          replicas: 3,
          nodes: ["Client", "API", "Cache", "DB"],
          stages: ["Edit", "Review", "CI", "Deploy"],
          loss: Math.max(0.05, 1 - progress),
        },
        ["Artifact", "Latency", "Versioning"],
      ),
    ["Artifact", "Latency", "Versioning"],
  ),
  lesson(
    "ml-batch",
    "Train on many examples per step.",
    "model",
    [
      ["real", "Real world", "Where batch and single shows up", "A concrete product moment that needs batch and single.", "Teams hit this when users or jobs depend on correct batch and single behavior under load and failure.", "The scene cast for batch and single."],
      ["why", "Why", "Why batch and single exists", "Train on many examples per step.", "Without a clear approach, systems guess, block, or lose data. Batch and single names the mechanism that removes that guesswork.", "The labeled mechanism."],
      ["how", "How", "How batch and single works", "Follow the internal steps that implement batch and single.", "Inputs enter, state updates, and outputs leave along a defined path. Changing the control below should change what you see.", "Moving token / active node."],
      ["fail", "Failure", "When batch and single goes wrong", "Stress the size control and watch the failure mode.", "Real systems surface timeouts, contention, skew, or wrong answers. Name the failure before you paper over it.", "Dimmed or alternate path."],
      ["practice", "Practice", "Check your model of batch and single", "Answer from the mechanism, not the UI chrome.", "If you can explain the worked path and one failure, you can reuse batch and single in design interviews and on-call.", "Checkpoint."],
    ],
    [choice("mode", "Size", [["1", "1"], ["32", "32"]], "32")],
    {
      prompt: "Larger batches tend to:",
      options: ["Noisier gradients", "Smoother gradient estimates", "Delete features"],
      answer: 1,
      explain: "Average loss over the batch.",
    },
    (choiceMap, step, progress) =>
      view(
        choiceMap.mode
          ? `Mode ${choiceMap.mode} · step ${step + 1} · p=${progress.toFixed(2)}`
          : `Step ${step + 1}`,
        [
          ["Step", String(step + 1)],
          ["Mode", String(choiceMap.mode ?? "32")],
          ["Progress", progress.toFixed(2)],
        ],
        {
          title: "Batch and single",
          focus: choiceMap.mode ?? "32",
          hop: step,
          packet: "Batch and single",
          caption: "Train on many examples per step.",
          detail: `Interactive control: Size.`,
          kind: "batch",
          cells: ["A", "B", "C", "D"],
          pages: 4,
          replicas: 3,
          nodes: ["Client", "API", "Cache", "DB"],
          stages: ["Edit", "Review", "CI", "Deploy"],
          loss: Math.max(0.05, 1 - progress),
        },
        ["Batch size", "Noise", "Throughput"],
      ),
    ["Batch size", "Noise", "Throughput"],
  ),
];
