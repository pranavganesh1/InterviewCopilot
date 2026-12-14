import { aluLesson } from "./computer-architecture/processor/registers-alu/lesson";
import { branchLesson } from "./computer-architecture/processor/branch/lesson";
import { fetchLesson } from "./computer-architecture/processor/fetch-decode-execute/lesson";
import { interruptLesson } from "./computer-architecture/processor/interrupt/lesson";
import { pipelineLesson } from "./computer-architecture/processor/pipeline/lesson";
import { cacheLesson } from "./computer-architecture/memory/cache/lesson";
import { dmaLesson } from "./computer-architecture/memory/dma/lesson";
import { hierarchyLesson } from "./computer-architecture/memory/hierarchy/lesson";
import { ssdLesson } from "./computer-architecture/memory/ssd-ram/lesson";
import { twoCoresLesson } from "./computer-architecture/memory/two-cores/lesson";
import { isolationLesson } from "./cybersecurity/boundaries/process-isolation/lesson";
import { fileBlocksLesson } from "./operating-systems/storage/file-blocks/lesson";
import { pageFaultLesson } from "./operating-systems/memory/page-fault/lesson";
import { tlbLesson } from "./operating-systems/memory/tlb/lesson";
import { deadlockLesson } from "./operating-systems/processes/deadlock/lesson";
import { mutexLesson } from "./operating-systems/processes/mutex/lesson";
import { processesLesson } from "./operating-systems/processes/processes/lesson";
import { schedulingLesson } from "./operating-systems/processes/scheduling/lesson";
import { threadsLesson } from "./operating-systems/processes/threads/lesson";
import { syscallLesson } from "./operating-systems/kernel/system-call/lesson";
import type { CutawaySpec } from "../engine/cutaway";

/** Playable cutaway lessons, in catalog order. Paging keeps its own player. */
export const CUTAWAYS: CutawaySpec[] = [
  pageFaultLesson,
  tlbLesson,
  processesLesson,
  schedulingLesson,
  threadsLesson,
  deadlockLesson,
  mutexLesson,
  fileBlocksLesson,
  syscallLesson,
  fetchLesson,
  aluLesson,
  cacheLesson,
  pipelineLesson,
  branchLesson,
  twoCoresLesson,
  interruptLesson,
  dmaLesson,
  hierarchyLesson,
  ssdLesson,
  isolationLesson,
];

export function cutawayById(id: string): CutawaySpec | undefined {
  return CUTAWAYS.find((lesson) => lesson.id === id);
}
