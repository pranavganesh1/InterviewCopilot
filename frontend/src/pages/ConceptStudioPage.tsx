import { useParams } from "react-router-dom";
import LessonCatalog from "../features/conceptStudio/catalog/LessonCatalog";
import CutawayPlayer from "../features/conceptStudio/engine/CutawayPlayer";
import StudioPlayer from "../features/conceptStudio/engine/StudioPlayer";
import { cutawayById } from "../features/conceptStudio/lessons";
import { studioById } from "../features/conceptStudio/lessons/studio";
import PagingLesson from "../features/conceptStudio/lessons/operating-systems/memory/paging/PagingLesson";
import { lessonById } from "../features/conceptStudio/registry";

export default function ConceptStudioPage() {
  const { lessonId } = useParams();
  if (!lessonId) {
    return (
      <article className="mx-auto w-full pb-8" data-testid="concept-studio-status">
        <LessonCatalog />
      </article>
    );
  }
  const record = lessonById(lessonId);
  if (record?.status === "published" && record.id === "os-paging") {
    return (
      <article className="mx-auto w-full pb-8" data-testid="concept-studio-status">
        <PagingLesson />
      </article>
    );
  }
  const cutaway = record?.status === "published" ? cutawayById(record.id) : undefined;
  if (cutaway) {
    return (
      <article className="mx-auto w-full pb-8" data-testid="concept-studio-status">
        <CutawayPlayer spec={cutaway} />
      </article>
    );
  }
  const studio = record?.status === "published" ? studioById(record.id) : undefined;
  if (studio) {
    return (
      <article className="mx-auto w-full pb-8" data-testid="concept-studio-status">
        <StudioPlayer spec={studio} />
      </article>
    );
  }
  return (
    <article className="mx-auto w-full pb-8" data-testid="concept-studio-status">
      <LessonCatalog notice="That lesson is not published." />
    </article>
  );
}
