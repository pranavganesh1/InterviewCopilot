# InterviewCopilot frontend redesign roadmap

This is a proposal for review. It defines the experience to prototype, the order of delivery, and the checks that would make the redesign ready to ship.

## Product direction

InterviewCopilot helps someone turn their experience into interview practice, get feedback they can trust, and know what to practise next. The proposed default audience is students and early career candidates preparing for placements or their first role.

| Approach | Trade-off |
| --- | --- |
| Redesign the candidate journey first **(recommended)** | Improves the path from sign-in to useful feedback and establishes a design system the rest of the app can adopt. |
| Refresh the existing screens in place | Fastest visual improvement. The current onboarding choices and navigation still need separate product work. |
| Redesign every surface together | Gives the broadest visual consistency but delays user feedback and makes regressions harder to isolate. |

## The candidate journey

```mermaid
flowchart LR
    A[Choose a practice goal] --> B[Start or resume practice]
    A --> C[Add a résumé or project if useful]
    C --> B
    B --> D[Answer a question]
    D --> E[Review evidence and next step]
    E --> B
```

| Surface | Proposed experience | Done when |
| --- | --- | --- |
| Sign-in and onboarding | One clear first action: choose what to practise. Offer résumé upload and Deep Dive as ways to make practice more personal. Display progress only for a task with a defined finish. | A fresh candidate without a résumé or configured model can choose a goal and see it after refresh. A model-dependent action explains the blocker and offers a clear next step. |
| Home | Lead with the next action for the current goal or unfinished session. Put history and broader metrics below it. | A candidate can find their next action without opening a second page. An empty dashboard gives a useful first action. |
| Deep Dive and coach | Keep the transcript visible and the composer in reach. Show starter choices on a fresh chat. Give pending, saved, failed, and retry states distinct treatments. | A candidate can leave, return, and see the same conversation and next question. A retry neither loses the answer nor submits it twice. |
| Interview workspace | Give the question and answer most of the viewport. Bring in code or supporting tools when the question calls for them. Keep the timer and exit controls easy to find. | The user can read, answer, submit, and resume on desktop and phone. The coding editor remains usable with the keyboard and at a narrow width. |
| Feedback and next practice | Show what went well, the highest priority improvement, and what to practise next. Link each assessment claim to evidence where the API provides it. | Feedback distinguishes pending, unavailable, and ready reports. A candidate can start the suggested next practice from the report. |

## Interactive prototype

Use a local React prototype with synthetic data so it behaves like the app on a phone, desktop, and keyboard. Keep prototype screens outside the production bundle. Stitch or Figma can help explore visual directions if a shared design file is useful. The browser prototype is the review artifact for interaction and state.

Start with three clickable routes: a fresh candidate chooses a goal and starts practice, a returning candidate resumes Deep Dive, and a candidate finishes an interview and follows the feedback recommendation. Add a small prototype-only state switcher for empty, loading, missing model, reply failed, and feedback pending. Check the flows at 360, 768, and 1440 pixels.

Suggested visual direction: a calm interview studio. Use clear typography, dark and light themes, a restrained accent colour, strong focus indicators, and animation for transitions or feedback that respects reduced motion. Put detail in useful places such as transcript, code, and feedback. Avoid adding decorative panels to fill space.

## Delivery order

- [ ] **Baseline.** Walk the current onboarding, Deep Dive, interview, and report flows. Record the steps to the first useful question, the time spent waiting, and points where the next action is unclear. Use the previous onboarding audit as a starting point and recheck items against the current build.
- [ ] **Review the interactive prototype.** Make the three routes and failure states clickable. Ask a few representative candidates to choose a goal, recover a failed turn, and find their next practice with minimal prompting.
- [ ] **Build the shared foundation.** Set typography, spacing, colour, focus, and status patterns in `frontend/src/index.css` and shared components. Keep the existing React, Vite, React Router, and TanStack Query stack. Confirm the current shell and secondary routes still work before applying the new patterns to each screen.
- [ ] **Ship onboarding, Home, and coach as the first candidate slice.** Start with `OnboardingPage.tsx`, `DashboardPage.tsx`, and their feature modules. Preserve chat IDs, persisted messages, permissions, and goal data. Render backend decisions for progress, eligibility, and model access. Add an explicit API field if the UI needs a decision the backend does not currently expose.
- [ ] **Ship practice and feedback as the second slice.** Update `InterviewPage.tsx`, `ReportPage.tsx`, and their feature modules. Verify streaming, saving, resume, coding questions, and delayed feedback before rolling the shared styles into Track, Profile, and Readiness. Admin screens are a separate review.
- [ ] **Release checks.** Run the frontend build, lint, unit tests, and Playwright. Cover keyboard access, 200% zoom, narrow screens, both themes, and reduced motion. Compare route bundle sizes against the baseline. Run one signed-in journey against the real API with a configured model and a synthetic candidate, from goal selection through feedback. Track time to the first useful question, completion of the first answer, and recovery after a failed turn without logging private chat or résumé text.

## Decisions for the owner

1. **Audience.** Are placements and first-job candidates the initial audience, or should the first release serve experienced job switchers?
2. **Visual reference (optional).** A screenshot or link to a product you like, plus what you like about it, is enough. Share a logo or brand colours if you have them. The calm interview studio is the proposed default.
3. **Later release verification.** A synthetic résumé and a configured test account with model access will let us verify the signed-in journey. The prototype can use sample data without account access.
