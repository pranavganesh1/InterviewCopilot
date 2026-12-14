import { afterEach, beforeEach, describe, expect, it } from "vitest";
import {
  clearStudySession,
  continueLessonId,
  isStudied,
  markStudied,
  setStudyUser,
  studiedIds,
} from "./progress";

const store = new Map<string, string>();

beforeEach(() => {
  store.clear();
  Object.defineProperty(globalThis, "localStorage", {
    configurable: true,
    value: {
      getItem: (key: string) => store.get(key) ?? null,
      setItem: (key: string, value: string) => {
        store.set(key, value);
      },
      removeItem: (key: string) => {
        store.delete(key);
      },
      clear: () => store.clear(),
    },
  });
});

afterEach(() => {
  clearStudySession();
  store.clear();
});

describe("concept studio study progress", () => {
  it("keeps studied lessons separate per account", () => {
    setStudyUser("alice");
    markStudied("os-paging");
    expect(studiedIds()).toEqual(["os-paging"]);

    setStudyUser("bob");
    expect(studiedIds()).toEqual([]);
    markStudied("os-page-fault");
    expect(isStudied("os-page-fault")).toBe(true);
    expect(isStudied("os-paging")).toBe(false);

    setStudyUser("alice");
    expect(studiedIds()).toEqual(["os-paging"]);
  });

  it("hides progress after the study session is cleared", () => {
    setStudyUser("alice");
    markStudied("os-paging");
    clearStudySession();
    expect(studiedIds()).toEqual([]);
  });

  it("migrates the legacy shared key into the first signed-in account", () => {
    localStorage.setItem("ic.conceptStudio.studied", JSON.stringify(["os-tlb"]));
    setStudyUser("alice");
    expect(studiedIds()).toEqual(["os-tlb"]);
    expect(localStorage.getItem("ic.conceptStudio.studied")).toBeNull();
  });

  it("picks the first unstudied published lesson to continue", () => {
    setStudyUser("alice");
    markStudied("os-paging");
    expect(continueLessonId(["os-paging", "os-page-fault", "os-tlb"])).toBe("os-page-fault");
  });
});
