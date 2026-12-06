# CHCV role catalog

The `router` agent maintains this catalog. Choose the primary role by the user-facing behavior. When a change spans domains, add a supporting role and identify the shared files or behavior. Use the [file map](../../docs/app-file-map.md) to find entry points and the [technical reference](../skills/tuhoc-development/references/tuhoc-reference.md) to choose checks.

| Role | Scope |
| --- | --- |
| [Application UI](app-ui.md) | Profiles, subject selection, home, navigation, themes, and keyboard shortcuts. |
| [Lessons](lessons.md) | The lesson map, learning screen, Lesson/Level flows, and lesson progress. |
| [Exercises](exercises.md) | Exercise types, answer entry and dragging, feedback, results, and session recovery. |
| [Studio and Canvas](studio-canvas.md) | Authoring, layout editing, hitboxes, dragging, zooming, scrolling, and previews. |
| [Library](library.md) | My Library, reading, dictation, and writing practice. |
| [Flashcards](flashcards.md) | Decks, study sessions, floating vocabulary, and synchronization. |
| [Exams and fixed papers](exams.md) | Question banks, random and fixed papers, exam sessions, grading, and history. |
| [Data and learning materials](storage.md) | SQLite, JSON, backup, recovery, migration, and learning packages. |
| [Media and windows](media-runtime.md) | Audio, images, recording, Tk/SDL windows, DPI, and IME. |
| [Games](games.md) | Learning games and their application integration points. |
| [Setup and release](setup-release.md) | Startup, development environments, Windows packaging, and updates. |
| [Import questions from images](image-import.md) | Drafting, checking, and importing questions from images. |

Start a dragging defect in Exercises and involve Studio and Canvas if coordinates drift after scrolling. Start a fixed exam save defect in Exams and involve Data and learning materials if writing or recovery is involved. Start question drafting from images in Import questions from images and involve the role that owns the destination format.

Follow the [handoff and content approval workflow](../../AGENTS.md#agent-orchestration).
