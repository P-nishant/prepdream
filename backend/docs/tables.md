# Database Schema Reference

> **26 tables** across 6 domains. 9 existing unchanged, 3 existing modified, 14 new.
>
> All tables use UUID primary keys and UTC timestamps.
> Base mixins: `UUIDPrimaryKeyMixin` (id), `TimestampMixin` (created_at, updated_at).

---

## ER Diagram

```mermaid
erDiagram
    organizations ||--|{ users : "employs"
    organizations ||--|{ subjects : "owns"
    organizations ||--|{ batches : "manages"
    organizations ||--|{ documents : "uploads"
    organizations ||--|{ concept_tags : "scoped to"
    organizations ||--|{ assignments : "creates"
    organizations ||--|{ user_activity_log : "tracks"

    users ||--o| student_profiles : "has profile (students only)"
    users ||--|{ user_batches : "enrolled in"
    users ||--|{ user_progress : "tracks progress"
    users ||--|{ quiz_attempts : "takes quizzes"
    users ||--|{ review_schedule : "reviews chunks"
    users ||--|{ user_flashcard_reviews : "reviews flashcards"
    users ||--|{ user_feynman_attempts : "attempts explanations"
    users ||--|{ assignment_submissions : "submits"
    users ||--|{ user_activity_log : "generates events"
    users ||--|{ xp_log : "earns XP"
    users ||--|{ user_achievements : "unlocks"
    users ||--|{ streak_log : "maintains streak"

    batches ||--|{ user_batches : "contains students"
    batches ||--|{ assignments : "receives"

    subjects ||--|{ modules : "contains"

    modules ||--|{ chunks : "split into"
    modules ||--|{ quizzes : "tested by"
    modules ||--|{ flashcards : "recalled via"
    modules ||--|{ feynman_prompts : "explained via"

    documents ||--o| modules : "creates on processing"

    chunks ||--|{ quizzes : "generates"
    chunks ||--|{ flashcards : "generates"
    chunks ||--|{ feynman_prompts : "generates"
    chunks ||--|{ chunk_concept_tags : "tagged with"
    chunks ||--|{ review_schedule : "scheduled for review"
    chunks ||--|{ user_progress : "completion tracked"

    concept_tags ||--|{ chunk_concept_tags : "applied to chunks"

    quizzes ||--|{ quiz_attempts : "answered in"

    flashcards ||--|{ user_flashcard_reviews : "reviewed in"

    feynman_prompts ||--|{ user_feynman_attempts : "attempted in"

    assignments ||--|{ assignment_submissions : "tracked per student"

    achievements ||--|{ user_achievements : "unlocked by users"
```

---

## Domain 1: Organization

Coaching centers, users, roles, and student grouping.

---

### 1. `organizations`

Each coaching center is one row. This is the **tenant boundary** -- all content, students, and analytics are scoped to an organization.

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| `id` | UUID | PK | |
| `name` | VARCHAR(255) | NOT NULL | "ABC Coaching Center" |
| `slug` | VARCHAR(100) | UNIQUE, NOT NULL | URL-friendly: `"abc-coaching"` |
| `logo_url` | TEXT | NULLABLE | Organization logo |
| `is_active` | BOOLEAN | DEFAULT `true` | Soft-disable an entire center |
| `created_at` | TIMESTAMPTZ | NOT NULL | |
| `updated_at` | TIMESTAMPTZ | NOT NULL | |

**Indexes:**
- `UNIQUE(slug)`

**Data flow:**
- Created by platform admin or self-registration.
- Referenced by every content, batch, and assignment table via `org_id`.
- All queries in the app are scoped by `org_id` to enforce tenant isolation.

---

### 2. `users`

> **STATUS: EXISTING -- MODIFIED (add `org_id`, `role`; remove XP/streak/level columns)**

Login-level identity and authentication. Contains only auth credentials, role, and org membership. All student performance data (XP, streaks, level) lives in `student_profiles`.

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| `id` | UUID | PK | |
| **`org_id`** | **UUID** | **FK -> `organizations.id`, NOT NULL** | **NEW: which coaching center this user belongs to** |
| **`role`** | **VARCHAR(20)** | **NOT NULL** | **NEW: `admin` \| `teacher` \| `student`** |
| `email` | VARCHAR(255) | UNIQUE, NOT NULL | Login identity |
| `password_hash` | VARCHAR(255) | NOT NULL | bcrypt hash |
| `display_name` | VARCHAR(100) | NOT NULL | |
| `avatar_url` | TEXT | NULLABLE | |
| `is_active` | BOOLEAN | DEFAULT `true` | Soft-disable account |
| `last_login_at` | TIMESTAMPTZ | NULLABLE | Last successful login |
| `created_at` | TIMESTAMPTZ | NOT NULL | |
| `updated_at` | TIMESTAMPTZ | NOT NULL | |

**Indexes:**
- `UNIQUE(email)`
- `INDEX(org_id, role)` -- list all teachers in an org, list all students in an org

**Roles:**
| Role | Can upload content | Can create assignments | Can view analytics | Can learn |
|------|-------------------|----------------------|-------------------|-----------|
| `admin` | Yes | Yes | Yes (all students) | No |
| `teacher` | Yes | Yes | Yes (own batches) | No |
| `student` | No | No | Own progress only | Yes |

**Data flow:**
- Created on registration with org_id + role.
- Only stores auth/identity data -- no performance metrics.
- Students have a linked `student_profiles` row for XP, streaks, level.
- Every API request checks `org_id` + `role` for authorization and tenant scoping.

---

### 3. `student_profiles`

> **STATUS: NEW**

Student-specific performance data. Only users with `role = 'student'` have a row here. Separates learning metrics from the auth-level `users` table.

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| `id` | UUID | PK | |
| `user_id` | UUID | FK -> `users.id`, UNIQUE, NOT NULL | One-to-one with users |
| `total_xp` | INTEGER | DEFAULT `0` | Cumulative XP earned across all activities |
| `level` | INTEGER | DEFAULT `1` | Calculated from total_xp |
| `current_streak` | INTEGER | DEFAULT `0` | Consecutive active days |
| `longest_streak` | INTEGER | DEFAULT `0` | All-time best streak |
| `streak_freeze_available` | BOOLEAN | DEFAULT `true` | One-time streak save |
| `last_active_date` | DATE | NULLABLE | Last day student was active |
| `total_quizzes_attempted` | INTEGER | DEFAULT `0` | Lifetime quiz count |
| `total_quizzes_correct` | INTEGER | DEFAULT `0` | Lifetime correct answers |
| `total_flashcards_reviewed` | INTEGER | DEFAULT `0` | Lifetime flashcard reviews |
| `total_feynman_attempts` | INTEGER | DEFAULT `0` | Lifetime Feynman attempts |
| `total_modules_completed` | INTEGER | DEFAULT `0` | Lifetime module completions |
| `total_study_time_minutes` | INTEGER | DEFAULT `0` | Lifetime study time |
| `weekly_goal_target` | INTEGER | DEFAULT `5` | Study sessions per week goal |
| `weekly_goal_progress` | INTEGER | DEFAULT `0` | Current week progress |
| `created_at` | TIMESTAMPTZ | NOT NULL | |
| `updated_at` | TIMESTAMPTZ | NOT NULL | |

**Indexes:**
- `UNIQUE(user_id)` -- one-to-one relationship

**XP Sources (earned from):**
| Activity | XP Awarded | XPSource enum value |
|----------|-----------|---------------------|
| Completing active recall session | 15 | `active_recall_session` |
| Correct recall answer | 5 | `active_recall_correct` |
| Completing due spaced repetition review on time | 10 | `spaced_repetition_review` |
| Attempting Feynman explanation | 20 | `feynman_attempt` |
| High-quality Feynman explanation (LLM score > 0.8) | 30 | `feynman_quality_bonus` |
| Completing a quiz correctly | 10 | `quiz` |
| Completing a chunk | 10 | `chunk_completion` |
| Completing a module | 50 | `module_completion` |
| Unlocking next module | 25 | `module_unlock` |
| Daily study streak maintained | 15 | `streak_daily` |
| Weekly goal completed | 30 | `streak_weekly_goal` |

**Data flow:**
- Created automatically when a user registers with `role = 'student'`.
- `total_xp` / `level` updated whenever `xp_log` gets a new entry.
- Streak fields updated on `record_activity()` (daily login/study).
- Lifetime counters (`total_quizzes_attempted`, etc.) incremented on each activity -- these power the student dashboard and achievements.
- `weekly_goal_progress` resets every Monday via cron or on first activity of the week.
- All XP transactions are individually logged in `xp_log` for full history.

---

### 4. `batches`

Groups of students within a coaching center -- e.g., "JEE 2026 Morning Batch", "NEET Dropper Batch".

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| `id` | UUID | PK | |
| `org_id` | UUID | FK -> `organizations.id`, NOT NULL | |
| `name` | VARCHAR(255) | NOT NULL | "JEE 2026 Morning Batch" |
| `description` | TEXT | DEFAULT `''` | |
| `is_active` | BOOLEAN | DEFAULT `true` | Archive old batches |
| `created_at` | TIMESTAMPTZ | NOT NULL | |
| `updated_at` | TIMESTAMPTZ | NOT NULL | |

**Indexes:**
- `UNIQUE(org_id, name)` -- no duplicate batch names within an org
- `INDEX(org_id, is_active)`

**Data flow:**
- Created by admin/teacher.
- Students are enrolled via `user_batches`.
- Assignments are made at the batch level.
- Analytics can be filtered by batch.

---

### 5. `user_batches`

Many-to-many: which students belong to which batches.

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| `id` | UUID | PK | |
| `user_id` | UUID | FK -> `users.id`, NOT NULL | Must have `role = 'student'` |
| `batch_id` | UUID | FK -> `batches.id` (CASCADE), NOT NULL | |
| `enrolled_at` | TIMESTAMPTZ | NOT NULL | |
| `is_active` | BOOLEAN | DEFAULT `true` | Remove from batch without deleting history |

**Indexes:**
- `UNIQUE(user_id, batch_id)`
- `INDEX(batch_id)` -- list all students in a batch

**Data flow:**
- Teacher/admin enrolls students into a batch.
- When an assignment is created for a batch, `assignment_submissions` rows are auto-created for every active student in that batch.
- A student can belong to multiple batches (e.g., "Physics Batch" + "Chemistry Batch").

---

## Domain 2: Content

The learning material hierarchy: Subject > Module > Chunk, plus uploaded documents and concept tagging.

---

### 6. `subjects`

> **STATUS: EXISTING -- ADD `org_id` COLUMN**

Top-level content grouping within a coaching center.

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| `id` | UUID | PK | |
| **`org_id`** | **UUID** | **FK -> `organizations.id`, NOT NULL** | **NEW: tenant scope** |
| `name` | VARCHAR(255) | NOT NULL | "Physics", "Mathematics" |
| `description` | TEXT | DEFAULT `''` | |
| `icon_url` | TEXT | NULLABLE | |
| `order_index` | INTEGER | DEFAULT `0` | Display ordering |
| `is_active` | BOOLEAN | DEFAULT `true` | |
| `created_at` | TIMESTAMPTZ | NOT NULL | |
| `updated_at` | TIMESTAMPTZ | NOT NULL | |

**Indexes:**
- `INDEX(org_id, order_index)` -- list subjects for an org in order

**Data flow:**
- Created by admin/teacher for their org.
- Contains modules.
- Students see subjects scoped to their org only.

---

### 7. `modules`

> **STATUS: EXISTING -- MODIFIED (add `org_id`, `is_published`)**

A chapter or unit within a subject. Contains ordered chunks. Has unlock conditions. Teacher controls visibility via `is_published`; student-level unlock is computed per-student from `unlock_condition`.

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| `id` | UUID | PK | |
| **`org_id`** | **UUID** | **FK -> `organizations.id`, NOT NULL** | **NEW: tenant scope** |
| `subject_id` | UUID | FK -> `subjects.id`, NULLABLE | NULL for personal learning paths |
| `owner_id` | UUID | FK -> `users.id`, NULLABLE | Non-NULL only for personal uploads |
| `name` | VARCHAR(255) | NOT NULL | "Mechanics", "Thermodynamics" |
| `description` | TEXT | DEFAULT `''` | |
| `order_index` | INTEGER | DEFAULT `0` | Sequence within subject |
| `unlock_condition` | JSONB | NULLABLE | Multi-signal unlock criteria |
| `estimated_minutes` | INTEGER | DEFAULT `30` | Total estimated study time |
| `difficulty` | VARCHAR(20) | DEFAULT `'medium'` | `easy` \| `medium` \| `hard` |
| **`is_published`** | **BOOLEAN** | **DEFAULT `false`** | **NEW: teacher controls visibility. Must be `true` for students to see it.** |
| `is_active` | BOOLEAN | DEFAULT `true` | |
| `created_at` | TIMESTAMPTZ | NOT NULL | |
| `updated_at` | TIMESTAMPTZ | NOT NULL | |

**Indexes:**
- `INDEX(org_id, subject_id, order_index)`
- `INDEX(owner_id)`

**Visibility logic:**
- `is_published = false` -> module is hidden from all students (teacher hasn't released it yet).
- `is_published = true` AND `unlock_condition = NULL` -> visible and unlocked for all students.
- `is_published = true` AND `unlock_condition` set -> visible but locked until student meets the criteria on the prerequisite module.

**`unlock_condition` JSONB structure:**
```json
{
  "depends_on": "uuid-of-previous-module",
  "min_quiz_score": 70.0,
  "min_recall_score": 80.0,
  "min_time_spent_minutes": null
}
```

**Unlock evaluation logic:**
1. If `unlock_condition` is NULL -> module is always unlocked (typically the first module).
2. Otherwise, look up the student's scores on the `depends_on` module:
   - `quiz_score`: `COUNT(correct) / COUNT(*)` from `quiz_attempts` for that module.
   - `recall_score`: average of Feynman attempt scores + flashcard review pass rate.
   - `time_spent`: sum from `user_progress`.
3. All thresholds must be met to unlock.
4. If an `assignment` exists for this module, the assignment's criteria take precedence.

**Data flow:**
- Created by admin/teacher, or auto-created during PDF ingestion.
- Contains chunks, quizzes, flashcards, feynman_prompts.
- Referenced by assignments, user_progress, quiz_attempts.
- `difficulty` starts as LLM-classified, then adjusted dynamically based on cohort quiz pass rates.

---

### 8. `chunks`

> **STATUS: EXISTING -- NO SCHEMA CHANGE**

The atomic learning unit. A student reads one chunk, gets quizzed, does active recall, and reviews it via spaced repetition.

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| `id` | UUID | PK | |
| `module_id` | UUID | FK -> `modules.id` (CASCADE), NOT NULL | |
| `title` | VARCHAR(255) | NOT NULL | LLM-detected section title |
| `content` | TEXT | NOT NULL | Full text content |
| `summary` | TEXT | DEFAULT `''` | LLM-generated summary |
| `key_points` | JSONB | DEFAULT `[]` | LLM-generated key takeaways |
| `order_index` | INTEGER | DEFAULT `0` | Sequence within module |
| `reading_time_seconds` | INTEGER | DEFAULT `180` | Estimated reading time |
| `metadata` | JSONB | DEFAULT `{}` | Source filename, page numbers, etc. |
| `created_at` | TIMESTAMPTZ | NOT NULL | |
| `updated_at` | TIMESTAMPTZ | NOT NULL | |

**Indexes:**
- `INDEX(module_id, order_index)`

**Data flow:**
- Created during PDF ingestion (background task).
- `summary` and `key_points` populated by LLM (currently placeholder data).
- Generates quizzes, flashcards, and feynman_prompts.
- Tagged with concept_tags for interleaving.
- Tracked in review_schedule for spaced repetition.
- Tracked in user_progress for completion.

---

### 9. `documents`

Tracks uploaded PDF files and their processing status.

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| `id` | UUID | PK | |
| `org_id` | UUID | FK -> `organizations.id`, NOT NULL | |
| `uploaded_by` | UUID | FK -> `users.id`, NOT NULL | Teacher/admin |
| `module_id` | UUID | FK -> `modules.id`, NULLABLE | Linked after processing creates the module |
| `filename` | VARCHAR(255) | NOT NULL | Original: `"physics_ch1.pdf"` |
| `s3_bucket` | VARCHAR(255) | NOT NULL | AWS S3 bucket |
| `s3_key` | VARCHAR(512) | NOT NULL | `"orgs/{org_id}/docs/{doc_id}.pdf"` |
| `file_size_bytes` | INTEGER | NOT NULL | |
| `page_count` | INTEGER | NULLABLE | Populated after text extraction |
| `processing_status` | VARCHAR(20) | NOT NULL, DEFAULT `'pending'` | See states below |
| `processing_progress` | INTEGER | DEFAULT `0` | 0-100 for progress bar |
| `error_message` | TEXT | NULLABLE | Error details if `failed` |
| `created_at` | TIMESTAMPTZ | NOT NULL | |
| `processed_at` | TIMESTAMPTZ | NULLABLE | When processing completed |

**Indexes:**
- `INDEX(org_id, processing_status)`
- `INDEX(uploaded_by)`

**Processing status lifecycle:**
```
pending -> processing -> completed
                     \-> failed
```

| Status | Meaning |
|--------|---------|
| `pending` | Uploaded to S3, waiting for background task |
| `processing` | Background task is extracting text, generating content |
| `completed` | Module + chunks + quizzes + flashcards + feynman_prompts created |
| `failed` | Something went wrong; check `error_message` |

**Data flow:**
1. Teacher uploads PDF via API.
2. API saves raw bytes to S3, creates `documents` row with status `pending`.
3. API returns `document_id` immediately.
4. Background task picks up pending document:
   - Extracts text (PyMuPDF)
   - LLM detects structure
   - Creates module + chunks
   - LLM generates summaries, quizzes, flashcards, feynman_prompts, concept_tags
   - Updates `processing_progress` as it goes (0-100)
   - On success: sets `processing_status = completed`, links `module_id`
   - On failure: sets `processing_status = failed`, writes `error_message`
5. Teacher polls `GET /documents/{id}/status` for progress.

---

### 10. `concept_tags`

Topic/concept labels extracted by LLM from chunk content. Used for interleaving practice.

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| `id` | UUID | PK | |
| `org_id` | UUID | FK -> `organizations.id`, NOT NULL | Scoped per org |
| `name` | VARCHAR(100) | NOT NULL | `"newton_laws"`, `"thermodynamics"` |
| `created_at` | TIMESTAMPTZ | NOT NULL | |

**Indexes:**
- `UNIQUE(org_id, name)` -- deduplicated within org

**Data flow:**
- LLM extracts concept tags from each chunk during ingestion.
- Tags are upserted (create if new, reuse if existing name within org).
- Linked to chunks via `chunk_concept_tags`.
- Interleaving algorithm queries: "give me quizzes/flashcards from chunks tagged with 3 different concepts."

---

### 11. `chunk_concept_tags`

Many-to-many junction between chunks and concept tags.

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| `id` | UUID | PK | |
| `chunk_id` | UUID | FK -> `chunks.id` (CASCADE), NOT NULL | |
| `concept_tag_id` | UUID | FK -> `concept_tags.id` (CASCADE), NOT NULL | |

**Indexes:**
- `UNIQUE(chunk_id, concept_tag_id)`
- `INDEX(concept_tag_id)` -- find all chunks for a concept

**Data flow:**
- Created during ingestion when LLM extracts tags.
- A chunk about "Newton's Third Law" might have tags: `newton_laws`, `force_pairs`, `mechanics`.
- Interleaving queries join through this table to find content from different concepts.

---

## Domain 3: Assessment & Learning Techniques

Quizzes, flashcards (active recall), Feynman technique, and spaced repetition.

---

### 12. `quizzes`

> **STATUS: EXISTING -- NO SCHEMA CHANGE**

Quiz questions auto-generated by LLM from chunk content (2-3 per chunk).

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| `id` | UUID | PK | |
| `module_id` | UUID | FK -> `modules.id` (CASCADE), NOT NULL | |
| `chunk_id` | UUID | FK -> `chunks.id` (SET NULL), NULLABLE | Source chunk |
| `question` | TEXT | NOT NULL | |
| `question_type` | VARCHAR(20) | DEFAULT `'mcq'` | `mcq` \| `true_false` \| `short_answer` \| `fill_blank` |
| `options` | JSONB | NULLABLE | MCQ options: `["A. ...", "B. ...", "C. ...", "D. ..."]` |
| `correct_answer` | TEXT | NOT NULL | |
| `explanation` | TEXT | DEFAULT `''` | Shown after answering |
| `difficulty` | VARCHAR(20) | DEFAULT `'medium'` | LLM-classified, dynamically adjusted |
| `xp_reward` | INTEGER | DEFAULT `10` | |
| `created_at` | TIMESTAMPTZ | NOT NULL | |
| `updated_at` | TIMESTAMPTZ | NOT NULL | |

**Indexes:**
- `INDEX(module_id)`
- `INDEX(chunk_id)`

**Dynamic difficulty adjustment:**
- Periodically compute pass rate from `quiz_attempts` across all students in the org.
- If pass rate < 20% -> downgrade `difficulty` (or flag for teacher review).
- If pass rate > 90% -> upgrade `difficulty`.

**Data flow:**
- Generated by LLM during PDF ingestion (2-3 per chunk).
- Students answer quizzes -> `quiz_attempts` rows created.
- Quiz score on a module's quizzes feeds into module unlock evaluation.
- Referenced in interleaving practice via chunk's concept_tags.

---

### 13. `quiz_attempts`

> **STATUS: EXISTING -- NO SCHEMA CHANGE**

Every quiz answer a student submits.

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| `id` | UUID | PK | |
| `user_id` | UUID | FK -> `users.id`, NOT NULL | |
| `quiz_id` | UUID | FK -> `quizzes.id`, NOT NULL | |
| `selected_answer` | TEXT | NOT NULL | What the student chose |
| `is_correct` | BOOLEAN | NOT NULL | |
| `time_taken_seconds` | INTEGER | DEFAULT `0` | |
| `attempted_at` | TIMESTAMPTZ | NOT NULL | |

**Indexes:**
- `INDEX(user_id, quiz_id)`
- `INDEX(user_id)` -- all attempts by a student

**Data flow:**
- Created when student answers a quiz.
- Used to compute: module quiz_score (for unlock), assignment_submissions.quiz_score, dynamic difficulty adjustment, learning curve analytics.
- Also triggers XP award + `user_activity_log` entry.

---

### 14. `flashcards`

Active recall cards generated by LLM. Simpler than quizzes -- front/back pairs.

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| `id` | UUID | PK | |
| `chunk_id` | UUID | FK -> `chunks.id` (CASCADE), NOT NULL | Source chunk |
| `module_id` | UUID | FK -> `modules.id` (CASCADE), NOT NULL | Denormalized for fast queries |
| `front` | TEXT | NOT NULL | Cue: "What is Newton's First Law?" |
| `back` | TEXT | NOT NULL | Answer: "An object at rest stays at rest..." |
| `difficulty` | VARCHAR(20) | DEFAULT `'medium'` | |
| `order_index` | INTEGER | DEFAULT `0` | |
| `created_at` | TIMESTAMPTZ | NOT NULL | |
| `updated_at` | TIMESTAMPTZ | NOT NULL | |

**Indexes:**
- `INDEX(module_id)`
- `INDEX(chunk_id)`

**Data flow:**
- Generated by LLM during ingestion (3-5 per chunk).
- Active recall session: student reads chunk -> content hidden -> flashcards shown.
- Each flashcard review tracked in `user_flashcard_reviews` with SM-2 spaced repetition.
- Used in interleaving: mixed with flashcards from chunks with different concept tags.

---

### 15. `feynman_prompts`

Feynman technique content. Asks students to explain a concept in simple terms.

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| `id` | UUID | PK | |
| `chunk_id` | UUID | FK -> `chunks.id` (CASCADE), NOT NULL | |
| `module_id` | UUID | FK -> `modules.id` (CASCADE), NOT NULL | Denormalized |
| `concept_title` | VARCHAR(255) | NOT NULL | "Newton's Third Law" |
| `concept_description` | TEXT | NOT NULL | What the concept is about |
| `key_points_to_cover` | JSONB | NOT NULL | `["action-reaction pairs", "equal and opposite forces"]` |
| `simple_explanation_example` | TEXT | NOT NULL | LLM-generated ELI5 reference |
| `difficulty` | VARCHAR(20) | DEFAULT `'medium'` | |
| `created_at` | TIMESTAMPTZ | NOT NULL | |
| `updated_at` | TIMESTAMPTZ | NOT NULL | |

**Indexes:**
- `INDEX(module_id)`

**Data flow:**
- One per chunk, generated by LLM during ingestion.
- Student reads the prompt, writes their own explanation.
- Explanation submitted -> LLM compares with correct content, scores it.
- Result stored in `user_feynman_attempts`.
- Feynman score feeds into recall_score for module unlock.

---

### 16. `user_feynman_attempts`

Records of student Feynman explanations with AI-generated feedback.

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| `id` | UUID | PK | |
| `user_id` | UUID | FK -> `users.id`, NOT NULL | |
| `feynman_prompt_id` | UUID | FK -> `feynman_prompts.id`, NOT NULL | |
| `user_explanation` | TEXT | NOT NULL | What the student wrote |
| `ai_feedback` | TEXT | NOT NULL | LLM feedback: missing points, suggestions |
| `score` | FLOAT | NOT NULL | 0.0 - 1.0 |
| `covered_key_points` | JSONB | NOT NULL | Which key points they addressed |
| `attempted_at` | TIMESTAMPTZ | NOT NULL | |

**Indexes:**
- `INDEX(user_id, feynman_prompt_id)`

**Data flow:**
1. Student gets Feynman prompt (concept + key_points_to_cover).
2. Student writes explanation in their own words.
3. API sends student explanation + correct content to LLM.
4. LLM returns: feedback text, score (0-1), which key points were covered.
5. Stored here.
6. Score contributes to `recall_score` for module unlock + `assignment_submissions`.
7. `user_activity_log` entry created.

---

### 17. `user_flashcard_reviews`

Spaced repetition tracking for individual flashcards. Same SM-2 algorithm as `review_schedule`.

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| `id` | UUID | PK | |
| `user_id` | UUID | FK -> `users.id`, NOT NULL | |
| `flashcard_id` | UUID | FK -> `flashcards.id`, NOT NULL | |
| `ease_factor` | FLOAT | DEFAULT `2.5` | SM-2 ease factor |
| `interval_days` | INTEGER | DEFAULT `0` | Days until next review |
| `repetition_count` | INTEGER | DEFAULT `0` | How many times reviewed |
| `next_review_date` | DATE | NULLABLE | When next due |
| `last_reviewed_at` | TIMESTAMPTZ | NULLABLE | |

**Indexes:**
- `UNIQUE(user_id, flashcard_id)`
- `INDEX(user_id, next_review_date)` -- fetch due reviews

**SM-2 algorithm (same as `review_schedule`):**
- Student rates recall quality 0-5.
- Quality >= 3: increase interval (`1d -> 3d -> interval * ease_factor`).
- Quality < 3: reset to 1 day.
- Ease factor adjusted: `EF = max(1.3, EF + 0.1 - (5-q) * (0.08 + (5-q) * 0.02))`

**Data flow:**
- Created when student first reviews a flashcard.
- Updated on each subsequent review.
- Daily review feed: `SELECT WHERE next_review_date <= today`.
- Pass rate contributes to `recall_score` for module unlock.

---

### 18. `review_schedule`

> **STATUS: EXISTING -- NO SCHEMA CHANGE**

SM-2 spaced repetition schedule for chunk-level reviews.

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| `id` | UUID | PK | |
| `user_id` | UUID | FK -> `users.id`, NOT NULL | |
| `chunk_id` | UUID | FK -> `chunks.id`, NOT NULL | |
| `ease_factor` | FLOAT | DEFAULT `2.5` | |
| `interval_days` | INTEGER | DEFAULT `0` | |
| `repetition_count` | INTEGER | DEFAULT `0` | |
| `next_review_date` | DATE | NULLABLE | |
| `last_reviewed_at` | TIMESTAMPTZ | NULLABLE | |

**Indexes:**
- `UNIQUE(user_id, chunk_id)`
- `INDEX(user_id, next_review_date)`

**Data flow:**
- Created when student completes reading a chunk.
- Updated each time student does a spaced repetition review.
- Daily review feed merges this with `user_flashcard_reviews`.

---

## Domain 4: Assignments

Teacher-driven task management: assign modules to batches with criteria and deadlines.

---

### 19. `assignments`

A teacher assigns a specific module to a batch with passing criteria and an optional deadline.

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| `id` | UUID | PK | |
| `org_id` | UUID | FK -> `organizations.id`, NOT NULL | |
| `batch_id` | UUID | FK -> `batches.id`, NOT NULL | Assigned to this batch |
| `module_id` | UUID | FK -> `modules.id`, NOT NULL | The module to complete |
| `assigned_by` | UUID | FK -> `users.id`, NOT NULL | Teacher/admin who created it |
| `title` | VARCHAR(255) | NOT NULL | "Complete Newton's Laws by Friday" |
| `instructions` | TEXT | DEFAULT `''` | Optional teacher notes |
| `due_date` | TIMESTAMPTZ | NULLABLE | Deadline (NULL = no deadline) |
| `min_quiz_score` | FLOAT | DEFAULT `70.0` | Minimum quiz % to pass |
| `min_recall_score` | FLOAT | DEFAULT `80.0` | Minimum recall % to pass |
| `require_feynman` | BOOLEAN | DEFAULT `false` | Must complete at least one Feynman attempt? |
| `is_active` | BOOLEAN | DEFAULT `true` | |
| `created_at` | TIMESTAMPTZ | NOT NULL | |
| `updated_at` | TIMESTAMPTZ | NOT NULL | |

**Indexes:**
- `UNIQUE(batch_id, module_id)` -- one assignment per module per batch
- `INDEX(batch_id, is_active)`
- `INDEX(org_id, created_at)`

**Data flow:**
- Teacher creates assignment -> system auto-creates `assignment_submissions` for every active student in the batch.
- Assignment criteria override module-level `unlock_condition` when present.
- Teacher can view aggregate pass/fail rates across the batch.

---

### 20. `assignment_submissions`

Per-student progress and scores against an assignment. One row per student per assignment.

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| `id` | UUID | PK | |
| `assignment_id` | UUID | FK -> `assignments.id`, NOT NULL | |
| `user_id` | UUID | FK -> `users.id`, NOT NULL | |
| `status` | VARCHAR(20) | NOT NULL, DEFAULT `'pending'` | See states below |
| `quiz_score` | FLOAT | DEFAULT `0.0` | Computed from `quiz_attempts` |
| `recall_score` | FLOAT | DEFAULT `0.0` | Computed from feynman + flashcard |
| `feynman_completed` | BOOLEAN | DEFAULT `false` | |
| `time_spent_minutes` | INTEGER | DEFAULT `0` | Total study time on this module |
| `completion_percent` | FLOAT | DEFAULT `0.0` | Overall chunk completion |
| `is_passed` | BOOLEAN | DEFAULT `false` | Met all assignment criteria? |
| `started_at` | TIMESTAMPTZ | NULLABLE | When student first opened it |
| `submitted_at` | TIMESTAMPTZ | NULLABLE | When student finished |
| `graded_at` | TIMESTAMPTZ | NULLABLE | When system confirmed grade |

**Indexes:**
- `UNIQUE(assignment_id, user_id)`
- `INDEX(user_id, status)`
- `INDEX(assignment_id, is_passed)` -- batch-level pass rate

**Status lifecycle:**
```
pending -> in_progress -> submitted -> graded
                                   \-> overdue (if past due_date)
```

| Status | Trigger |
|--------|---------|
| `pending` | Auto-created when assignment is created |
| `in_progress` | Student opens/starts the assignment |
| `submitted` | All criteria met (auto) or manually submitted |
| `graded` | System/teacher confirms final grade |
| `overdue` | `due_date` passed and not yet submitted |

**Score computation:**
```
quiz_score = COUNT(correct) / COUNT(*) * 100
             FROM quiz_attempts
             WHERE quiz.module_id = assignment.module_id
             AND user_id = student

recall_score = AVG(
    feynman_scores for this module,
    flashcard_pass_rate for this module
) * 100

is_passed = quiz_score >= assignment.min_quiz_score
        AND recall_score >= assignment.min_recall_score
        AND (feynman_completed OR NOT assignment.require_feynman)
```

**Data flow:**
- Auto-created when teacher creates an assignment (one row per student in batch).
- Updated incrementally as student completes quizzes, flashcard reviews, Feynman attempts.
- Teacher dashboard shows: per-student scores, batch pass rates, overdue count.

---

## Domain 5: Progress & Analytics

Tracking learning progress and comprehensive activity logging.

---

### 21. `user_progress`

> **STATUS: EXISTING -- NO SCHEMA CHANGE**

Tracks completion per user per module and per chunk.

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| `id` | UUID | PK | |
| `user_id` | UUID | FK -> `users.id`, NOT NULL | |
| `module_id` | UUID | FK -> `modules.id`, NOT NULL | |
| `chunk_id` | UUID | FK -> `chunks.id`, NULLABLE | NULL = module-level progress |
| `status` | VARCHAR(20) | DEFAULT `'not_started'` | `not_started` \| `in_progress` \| `completed` |
| `completion_percent` | FLOAT | DEFAULT `0.0` | |
| `mastery_score` | FLOAT | DEFAULT `0.0` | Composite mastery metric |
| `started_at` | TIMESTAMPTZ | NULLABLE | |
| `completed_at` | TIMESTAMPTZ | NULLABLE | |

**Indexes:**
- `UNIQUE(user_id, module_id, chunk_id)`
- `INDEX(user_id, module_id)`
- `INDEX(user_id, chunk_id)`

**Data flow:**
- Created when student starts reading a module/chunk.
- Updated as chunks are completed.
- Module-level row tracks overall completion %.
- Feeds into assignment_submissions.completion_percent.

---

### 22. `user_activity_log`

Append-only event stream recording every scored student action. This is the analytics backbone.

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| `id` | UUID | PK | |
| `user_id` | UUID | FK -> `users.id`, NOT NULL | |
| `org_id` | UUID | FK -> `organizations.id`, NOT NULL | For fast org-scoped queries |
| `activity_type` | VARCHAR(30) | NOT NULL | See types below |
| `module_id` | UUID | NULLABLE | Context: which module |
| `chunk_id` | UUID | NULLABLE | Context: which chunk |
| `reference_id` | UUID | NULLABLE | FK to source record (quiz_attempt, feynman_attempt, etc.) |
| `score` | FLOAT | NULLABLE | Score for this activity (0.0 - 1.0) |
| `time_spent_seconds` | INTEGER | NULLABLE | Duration of this activity |
| `metadata` | JSONB | DEFAULT `{}` | Extra context |
| `created_at` | TIMESTAMPTZ | NOT NULL | |

**Indexes:**
- `INDEX(user_id, created_at)` -- student timeline
- `INDEX(org_id, activity_type, created_at)` -- org-level analytics
- `INDEX(user_id, module_id, activity_type)` -- per-module breakdown

**This is a write-only (append-only) table. Rows are never updated or deleted.**

**Activity types:**

| `activity_type` | Logged when | `score` contains | `reference_id` points to |
|-----------------|------------|------------------|--------------------------|
| `chunk_read` | Student finishes reading a chunk | `NULL` | `chunks.id` |
| `quiz_attempt` | Student answers a quiz question | `1.0` (correct) / `0.0` (wrong) | `quiz_attempts.id` |
| `flashcard_review` | Student reviews a flashcard | quality 0-5 normalized to 0.0-1.0 | `user_flashcard_reviews.id` |
| `feynman_attempt` | Student submits Feynman explanation | 0.0 - 1.0 (LLM score) | `user_feynman_attempts.id` |
| `module_completed` | Student finishes all chunks | completion % as 0.0-1.0 | `modules.id` |
| `assignment_submitted` | Student completes an assignment | overall score 0.0-1.0 | `assignment_submissions.id` |
| `review_completed` | Spaced repetition review done | quality 0-5 normalized to 0.0-1.0 | `review_schedule.id` |

**Analytics queries powered by this table:**

```sql
-- Learning curve (weekly accuracy trend)
SELECT
    DATE_TRUNC('week', created_at) AS week,
    AVG(score) AS avg_score
FROM user_activity_log
WHERE user_id = :uid
  AND activity_type IN ('quiz_attempt', 'flashcard_review')
GROUP BY week
ORDER BY week;

-- Weak modules
SELECT
    module_id,
    AVG(score) AS avg_score
FROM user_activity_log
WHERE user_id = :uid AND activity_type = 'quiz_attempt'
GROUP BY module_id
ORDER BY avg_score ASC;

-- Retention rate (review scores over time)
SELECT
    AVG(score) AS retention
FROM user_activity_log
WHERE user_id = :uid
  AND activity_type = 'review_completed'
  AND created_at > :first_attempt_date + INTERVAL '7 days';

-- Batch-level performance for teacher dashboard
SELECT
    ual.user_id,
    u.display_name,
    AVG(ual.score) AS avg_score,
    COUNT(*) AS total_activities
FROM user_activity_log ual
JOIN user_batches ub ON ub.user_id = ual.user_id
JOIN users u ON u.id = ual.user_id
WHERE ub.batch_id = :batch_id
  AND ual.activity_type = 'quiz_attempt'
GROUP BY ual.user_id, u.display_name
ORDER BY avg_score DESC;
```

---

## Domain 6: Gamification

> **ALL EXISTING -- NO CHANGES**

---

### 23. `xp_log`

> **STATUS: EXISTING -- NO SCHEMA CHANGE (expand `XPSource` enum in application code)**

Immutable, append-only log of every XP transaction. Each row answers: "user X earned Y XP from activity Z at time T." This is the full XP history.

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| `id` | UUID | PK | |
| `user_id` | UUID | FK -> `users.id`, NOT NULL | |
| `xp_amount` | INTEGER | NOT NULL | Points earned |
| `source` | VARCHAR(30) | NOT NULL | `XPSource` enum value (see below) |
| `reference_id` | UUID | NULLABLE | ID of the source entity (quiz_attempt, feynman_attempt, etc.) |
| `created_at` | TIMESTAMPTZ | NOT NULL | |

**Indexes:**
- `INDEX(user_id)` -- all XP for a student
- `INDEX(user_id, source)` -- XP breakdown by source type

**`XPSource` enum (expanded):**

| Value | When earned | Default XP | `reference_id` points to |
|-------|------------|-----------|--------------------------|
| `quiz` | Correct quiz answer | 10 | `quiz_attempts.id` |
| `chunk_completion` | Finished reading a chunk | 10 | `chunks.id` |
| `active_recall_session` | Completed a recall session | 15 | `modules.id` |
| `active_recall_correct` | Each correct flashcard recall | 5 | `user_flashcard_reviews.id` |
| `spaced_repetition_review` | Completed a due review on time | 10 | `review_schedule.id` |
| `feynman_attempt` | Submitted a Feynman explanation | 20 | `user_feynman_attempts.id` |
| `feynman_quality_bonus` | High-quality explanation (LLM score > 0.8) | 30 | `user_feynman_attempts.id` |
| `module_completion` | Finished all chunks in a module | 50 | `modules.id` |
| `module_unlock` | Unlocked next module by meeting criteria | 25 | `modules.id` |
| `streak_daily` | Maintained daily study streak | 15 | NULL |
| `streak_weekly_goal` | Completed weekly study goal | 30 | NULL |
| `bonus` | Manual bonus from teacher/system | varies | NULL |

**Data flow:**
- A new row is appended on every XP-granting activity.
- `student_profiles.total_xp` is the running sum -- kept in sync on each insert.
- Never updated or deleted -- full audit trail.
- Teacher/admin can query: "How did student X earn their XP?" by grouping on `source`.|

---

### 24. `achievements`

Achievement definitions (global catalog).

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| `id` | UUID | PK | |
| `key` | VARCHAR(100) | UNIQUE, NOT NULL | `"first_quiz"`, `"streak_7"` |
| `name` | VARCHAR(255) | NOT NULL | "Quiz Starter" |
| `description` | TEXT | DEFAULT `''` | |
| `icon_url` | TEXT | NULLABLE | |
| `condition_type` | VARCHAR(50) | NOT NULL | Evaluation rule type |
| `threshold` | INTEGER | DEFAULT `0` | Numeric threshold |
| `xp_reward` | INTEGER | DEFAULT `50` | XP granted on unlock |

---

### 25. `user_achievements`

Which achievements each user has unlocked.

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| `id` | UUID | PK | |
| `user_id` | UUID | FK -> `users.id`, NOT NULL | |
| `achievement_id` | UUID | FK -> `achievements.id`, NOT NULL | |
| `unlocked_at` | TIMESTAMPTZ | NOT NULL | |

---

### 26. `streak_log`

Daily activity records for streak tracking.

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| `id` | UUID | PK | |
| `user_id` | UUID | FK -> `users.id`, NOT NULL | |
| `date` | TIMESTAMPTZ | NOT NULL | |
| `activity_count` | INTEGER | DEFAULT `0` | |
| `streak_frozen` | BOOLEAN | DEFAULT `false` | |

---

## Summary

| # | Table | Domain | Status |
|---|-------|--------|--------|
| 1 | `organizations` | Organization | **NEW** |
| 2 | `users` | Organization | EXISTING -- **MODIFIED** (add `org_id`, `role`; remove XP/streak/level) |
| 3 | `student_profiles` | Organization | **NEW** (XP, level, streak, lifetime counters) |
| 4 | `batches` | Organization | **NEW** |
| 5 | `user_batches` | Organization | **NEW** |
| 6 | `subjects` | Content | EXISTING -- **MODIFIED** (add `org_id`) |
| 7 | `modules` | Content | EXISTING -- **MODIFIED** (add `org_id`, `is_published`) |
| 8 | `chunks` | Content | EXISTING |
| 9 | `documents` | Content | **NEW** |
| 10 | `concept_tags` | Content | **NEW** |
| 11 | `chunk_concept_tags` | Content | **NEW** |
| 12 | `quizzes` | Assessment | EXISTING |
| 13 | `quiz_attempts` | Assessment | EXISTING |
| 14 | `flashcards` | Assessment | **NEW** |
| 15 | `feynman_prompts` | Assessment | **NEW** |
| 16 | `user_feynman_attempts` | Assessment | **NEW** |
| 17 | `user_flashcard_reviews` | Assessment | **NEW** |
| 18 | `review_schedule` | Assessment | EXISTING |
| 19 | `assignments` | Assignments | **NEW** |
| 20 | `assignment_submissions` | Assignments | **NEW** |
| 21 | `user_progress` | Progress | EXISTING |
| 22 | `user_activity_log` | Analytics | **NEW** |
| 23 | `xp_log` | Gamification | EXISTING (expand `XPSource` enum) |
| 24 | `achievements` | Gamification | EXISTING |
| 25 | `user_achievements` | Gamification | EXISTING |
| 26 | `streak_log` | Gamification | EXISTING |

**Totals:** 9 existing unchanged, 3 existing modified (`users`, `subjects`, `modules`), 14 new.

---

## PostgreSQL DDL

All CREATE TABLE statements ordered by foreign key dependencies. Run top to bottom.

```sql
-- ============================================================
-- Enable UUID generation
-- ============================================================
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";

-- ============================================================
-- DOMAIN 1: ORGANIZATION
-- ============================================================

-- 1. organizations
CREATE TABLE organizations (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    name            VARCHAR(255) NOT NULL,
    slug            VARCHAR(100) NOT NULL,
    logo_url        TEXT,
    is_active       BOOLEAN NOT NULL DEFAULT TRUE,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at      TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE UNIQUE INDEX uq_organizations_slug ON organizations (slug);

-- 2. users
CREATE TABLE users (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    org_id          UUID NOT NULL REFERENCES organizations (id),
    role            VARCHAR(20) NOT NULL,  -- 'admin' | 'teacher' | 'student'
    email           VARCHAR(255) NOT NULL,
    password_hash   VARCHAR(255) NOT NULL,
    display_name    VARCHAR(100) NOT NULL,
    avatar_url      TEXT,
    is_active       BOOLEAN NOT NULL DEFAULT TRUE,
    last_login_at   TIMESTAMPTZ,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at      TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE UNIQUE INDEX uq_users_email ON users (email);
CREATE INDEX ix_users_org_role ON users (org_id, role);

-- 3. student_profiles
CREATE TABLE student_profiles (
    id                          UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id                     UUID NOT NULL REFERENCES users (id) ON DELETE CASCADE,
    total_xp                    INTEGER NOT NULL DEFAULT 0,
    level                       INTEGER NOT NULL DEFAULT 1,
    current_streak              INTEGER NOT NULL DEFAULT 0,
    longest_streak              INTEGER NOT NULL DEFAULT 0,
    streak_freeze_available     BOOLEAN NOT NULL DEFAULT TRUE,
    last_active_date            DATE,
    total_quizzes_attempted     INTEGER NOT NULL DEFAULT 0,
    total_quizzes_correct       INTEGER NOT NULL DEFAULT 0,
    total_flashcards_reviewed   INTEGER NOT NULL DEFAULT 0,
    total_feynman_attempts      INTEGER NOT NULL DEFAULT 0,
    total_modules_completed     INTEGER NOT NULL DEFAULT 0,
    total_study_time_minutes    INTEGER NOT NULL DEFAULT 0,
    weekly_goal_target          INTEGER NOT NULL DEFAULT 5,
    weekly_goal_progress        INTEGER NOT NULL DEFAULT 0,
    created_at                  TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at                  TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE UNIQUE INDEX uq_student_profiles_user ON student_profiles (user_id);

-- 4. batches
CREATE TABLE batches (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    org_id          UUID NOT NULL REFERENCES organizations (id),
    name            VARCHAR(255) NOT NULL,
    description     TEXT NOT NULL DEFAULT '',
    is_active       BOOLEAN NOT NULL DEFAULT TRUE,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at      TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE UNIQUE INDEX uq_batches_org_name ON batches (org_id, name);
CREATE INDEX ix_batches_org_active ON batches (org_id, is_active);

-- 5. user_batches
CREATE TABLE user_batches (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id         UUID NOT NULL REFERENCES users (id),
    batch_id        UUID NOT NULL REFERENCES batches (id) ON DELETE CASCADE,
    enrolled_at     TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    is_active       BOOLEAN NOT NULL DEFAULT TRUE
);

CREATE UNIQUE INDEX uq_user_batches_user_batch ON user_batches (user_id, batch_id);
CREATE INDEX ix_user_batches_batch ON user_batches (batch_id);

-- ============================================================
-- DOMAIN 2: CONTENT
-- ============================================================

-- 6. subjects
CREATE TABLE subjects (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    org_id          UUID NOT NULL REFERENCES organizations (id),
    name            VARCHAR(255) NOT NULL,
    description     TEXT NOT NULL DEFAULT '',
    icon_url        TEXT,
    order_index     INTEGER NOT NULL DEFAULT 0,
    is_active       BOOLEAN NOT NULL DEFAULT TRUE,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at      TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX ix_subjects_org_order ON subjects (org_id, order_index);

-- 7. modules
CREATE TABLE modules (
    id                  UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    org_id              UUID NOT NULL REFERENCES organizations (id),
    subject_id          UUID REFERENCES subjects (id),
    owner_id            UUID REFERENCES users (id),
    name                VARCHAR(255) NOT NULL,
    description         TEXT NOT NULL DEFAULT '',
    order_index         INTEGER NOT NULL DEFAULT 0,
    unlock_condition    JSONB,
    estimated_minutes   INTEGER NOT NULL DEFAULT 30,
    difficulty          VARCHAR(20) NOT NULL DEFAULT 'medium',
    is_published        BOOLEAN NOT NULL DEFAULT FALSE,
    is_active           BOOLEAN NOT NULL DEFAULT TRUE,
    created_at          TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at          TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX ix_modules_org_subject_order ON modules (org_id, subject_id, order_index);
CREATE INDEX ix_modules_owner ON modules (owner_id);

-- 8. chunks
CREATE TABLE chunks (
    id                      UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    module_id               UUID NOT NULL REFERENCES modules (id) ON DELETE CASCADE,
    title                   VARCHAR(255) NOT NULL,
    content                 TEXT NOT NULL,
    summary                 TEXT NOT NULL DEFAULT '',
    key_points              JSONB NOT NULL DEFAULT '[]'::JSONB,
    order_index             INTEGER NOT NULL DEFAULT 0,
    reading_time_seconds    INTEGER NOT NULL DEFAULT 180,
    metadata                JSONB NOT NULL DEFAULT '{}'::JSONB,
    created_at              TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at              TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX ix_chunks_module_order ON chunks (module_id, order_index);

-- 9. documents
CREATE TABLE documents (
    id                      UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    org_id                  UUID NOT NULL REFERENCES organizations (id),
    uploaded_by             UUID NOT NULL REFERENCES users (id),
    module_id               UUID REFERENCES modules (id),
    filename                VARCHAR(255) NOT NULL,
    s3_bucket               VARCHAR(255) NOT NULL,
    s3_key                  VARCHAR(512) NOT NULL,
    file_size_bytes         INTEGER NOT NULL,
    page_count              INTEGER,
    processing_status       VARCHAR(20) NOT NULL DEFAULT 'pending',
    processing_progress     INTEGER NOT NULL DEFAULT 0,
    error_message           TEXT,
    created_at              TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    processed_at            TIMESTAMPTZ
);

CREATE INDEX ix_documents_org_status ON documents (org_id, processing_status);
CREATE INDEX ix_documents_uploaded_by ON documents (uploaded_by);

-- 10. concept_tags
CREATE TABLE concept_tags (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    org_id          UUID NOT NULL REFERENCES organizations (id),
    name            VARCHAR(100) NOT NULL,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE UNIQUE INDEX uq_concept_tags_org_name ON concept_tags (org_id, name);

-- 11. chunk_concept_tags
CREATE TABLE chunk_concept_tags (
    id                  UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    chunk_id            UUID NOT NULL REFERENCES chunks (id) ON DELETE CASCADE,
    concept_tag_id      UUID NOT NULL REFERENCES concept_tags (id) ON DELETE CASCADE
);

CREATE UNIQUE INDEX uq_chunk_concept_tags ON chunk_concept_tags (chunk_id, concept_tag_id);
CREATE INDEX ix_chunk_concept_tags_tag ON chunk_concept_tags (concept_tag_id);

-- ============================================================
-- DOMAIN 3: ASSESSMENT & LEARNING TECHNIQUES
-- ============================================================

-- 12. quizzes
CREATE TABLE quizzes (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    module_id       UUID NOT NULL REFERENCES modules (id) ON DELETE CASCADE,
    chunk_id        UUID REFERENCES chunks (id) ON DELETE SET NULL,
    question        TEXT NOT NULL,
    question_type   VARCHAR(20) NOT NULL DEFAULT 'mcq',
    options         JSONB,
    correct_answer  TEXT NOT NULL,
    explanation     TEXT NOT NULL DEFAULT '',
    difficulty      VARCHAR(20) NOT NULL DEFAULT 'medium',
    xp_reward       INTEGER NOT NULL DEFAULT 10,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at      TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX ix_quizzes_module ON quizzes (module_id);
CREATE INDEX ix_quizzes_chunk ON quizzes (chunk_id);

-- 13. quiz_attempts
CREATE TABLE quiz_attempts (
    id                  UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id             UUID NOT NULL REFERENCES users (id),
    quiz_id             UUID NOT NULL REFERENCES quizzes (id),
    selected_answer     TEXT NOT NULL,
    is_correct          BOOLEAN NOT NULL,
    time_taken_seconds  INTEGER NOT NULL DEFAULT 0,
    attempted_at        TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX ix_quiz_attempts_user_quiz ON quiz_attempts (user_id, quiz_id);
CREATE INDEX ix_quiz_attempts_user ON quiz_attempts (user_id);

-- 14. flashcards
CREATE TABLE flashcards (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    chunk_id        UUID NOT NULL REFERENCES chunks (id) ON DELETE CASCADE,
    module_id       UUID NOT NULL REFERENCES modules (id) ON DELETE CASCADE,
    front           TEXT NOT NULL,
    back            TEXT NOT NULL,
    difficulty      VARCHAR(20) NOT NULL DEFAULT 'medium',
    order_index     INTEGER NOT NULL DEFAULT 0,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at      TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX ix_flashcards_module ON flashcards (module_id);
CREATE INDEX ix_flashcards_chunk ON flashcards (chunk_id);

-- 15. feynman_prompts
CREATE TABLE feynman_prompts (
    id                              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    chunk_id                        UUID NOT NULL REFERENCES chunks (id) ON DELETE CASCADE,
    module_id                       UUID NOT NULL REFERENCES modules (id) ON DELETE CASCADE,
    concept_title                   VARCHAR(255) NOT NULL,
    concept_description             TEXT NOT NULL,
    key_points_to_cover             JSONB NOT NULL DEFAULT '[]'::JSONB,
    simple_explanation_example      TEXT NOT NULL,
    difficulty                      VARCHAR(20) NOT NULL DEFAULT 'medium',
    created_at                      TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at                      TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX ix_feynman_prompts_module ON feynman_prompts (module_id);

-- 16. user_feynman_attempts
CREATE TABLE user_feynman_attempts (
    id                  UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id             UUID NOT NULL REFERENCES users (id),
    feynman_prompt_id   UUID NOT NULL REFERENCES feynman_prompts (id),
    user_explanation    TEXT NOT NULL,
    ai_feedback         TEXT NOT NULL,
    score               DOUBLE PRECISION NOT NULL,
    covered_key_points  JSONB NOT NULL DEFAULT '[]'::JSONB,
    attempted_at        TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX ix_user_feynman_attempts_user_prompt ON user_feynman_attempts (user_id, feynman_prompt_id);

-- 17. user_flashcard_reviews
CREATE TABLE user_flashcard_reviews (
    id                  UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id             UUID NOT NULL REFERENCES users (id),
    flashcard_id        UUID NOT NULL REFERENCES flashcards (id),
    ease_factor         DOUBLE PRECISION NOT NULL DEFAULT 2.5,
    interval_days       INTEGER NOT NULL DEFAULT 0,
    repetition_count    INTEGER NOT NULL DEFAULT 0,
    next_review_date    DATE,
    last_reviewed_at    TIMESTAMPTZ
);

CREATE UNIQUE INDEX uq_user_flashcard_reviews ON user_flashcard_reviews (user_id, flashcard_id);
CREATE INDEX ix_user_flashcard_reviews_due ON user_flashcard_reviews (user_id, next_review_date);

-- 18. review_schedule
CREATE TABLE review_schedule (
    id                  UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id             UUID NOT NULL REFERENCES users (id),
    chunk_id            UUID NOT NULL REFERENCES chunks (id),
    ease_factor         DOUBLE PRECISION NOT NULL DEFAULT 2.5,
    interval_days       INTEGER NOT NULL DEFAULT 0,
    repetition_count    INTEGER NOT NULL DEFAULT 0,
    next_review_date    DATE,
    last_reviewed_at    TIMESTAMPTZ
);

CREATE UNIQUE INDEX uq_review_schedule_user_chunk ON review_schedule (user_id, chunk_id);
CREATE INDEX ix_review_schedule_due ON review_schedule (user_id, next_review_date);

-- ============================================================
-- DOMAIN 4: ASSIGNMENTS
-- ============================================================

-- 19. assignments
CREATE TABLE assignments (
    id                  UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    org_id              UUID NOT NULL REFERENCES organizations (id),
    batch_id            UUID NOT NULL REFERENCES batches (id),
    module_id           UUID NOT NULL REFERENCES modules (id),
    assigned_by         UUID NOT NULL REFERENCES users (id),
    title               VARCHAR(255) NOT NULL,
    instructions        TEXT NOT NULL DEFAULT '',
    due_date            TIMESTAMPTZ,
    min_quiz_score      DOUBLE PRECISION NOT NULL DEFAULT 70.0,
    min_recall_score    DOUBLE PRECISION NOT NULL DEFAULT 80.0,
    require_feynman     BOOLEAN NOT NULL DEFAULT FALSE,
    is_active           BOOLEAN NOT NULL DEFAULT TRUE,
    created_at          TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at          TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE UNIQUE INDEX uq_assignments_batch_module ON assignments (batch_id, module_id);
CREATE INDEX ix_assignments_batch_active ON assignments (batch_id, is_active);
CREATE INDEX ix_assignments_org_created ON assignments (org_id, created_at);

-- 20. assignment_submissions
CREATE TABLE assignment_submissions (
    id                  UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    assignment_id       UUID NOT NULL REFERENCES assignments (id),
    user_id             UUID NOT NULL REFERENCES users (id),
    status              VARCHAR(20) NOT NULL DEFAULT 'pending',
    quiz_score          DOUBLE PRECISION NOT NULL DEFAULT 0.0,
    recall_score        DOUBLE PRECISION NOT NULL DEFAULT 0.0,
    feynman_completed   BOOLEAN NOT NULL DEFAULT FALSE,
    time_spent_minutes  INTEGER NOT NULL DEFAULT 0,
    completion_percent  DOUBLE PRECISION NOT NULL DEFAULT 0.0,
    is_passed           BOOLEAN NOT NULL DEFAULT FALSE,
    started_at          TIMESTAMPTZ,
    submitted_at        TIMESTAMPTZ,
    graded_at           TIMESTAMPTZ
);

CREATE UNIQUE INDEX uq_assignment_submissions ON assignment_submissions (assignment_id, user_id);
CREATE INDEX ix_assignment_submissions_user_status ON assignment_submissions (user_id, status);
CREATE INDEX ix_assignment_submissions_passed ON assignment_submissions (assignment_id, is_passed);

-- ============================================================
-- DOMAIN 5: PROGRESS & ANALYTICS
-- ============================================================

-- 21. user_progress
CREATE TABLE user_progress (
    id                  UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id             UUID NOT NULL REFERENCES users (id),
    module_id           UUID NOT NULL REFERENCES modules (id),
    chunk_id            UUID REFERENCES chunks (id),
    status              VARCHAR(20) NOT NULL DEFAULT 'not_started',
    completion_percent  DOUBLE PRECISION NOT NULL DEFAULT 0.0,
    mastery_score       DOUBLE PRECISION NOT NULL DEFAULT 0.0,
    started_at          TIMESTAMPTZ,
    completed_at        TIMESTAMPTZ
);

CREATE UNIQUE INDEX uq_user_progress ON user_progress (user_id, module_id, chunk_id);
CREATE INDEX ix_user_progress_user_module ON user_progress (user_id, module_id);
CREATE INDEX ix_user_progress_user_chunk ON user_progress (user_id, chunk_id);

-- 22. user_activity_log (append-only)
CREATE TABLE user_activity_log (
    id                  UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id             UUID NOT NULL REFERENCES users (id),
    org_id              UUID NOT NULL REFERENCES organizations (id),
    activity_type       VARCHAR(30) NOT NULL,
    module_id           UUID,
    chunk_id            UUID,
    reference_id        UUID,
    score               DOUBLE PRECISION,
    time_spent_seconds  INTEGER,
    metadata            JSONB NOT NULL DEFAULT '{}'::JSONB,
    created_at          TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX ix_user_activity_log_user_time ON user_activity_log (user_id, created_at);
CREATE INDEX ix_user_activity_log_org_type ON user_activity_log (org_id, activity_type, created_at);
CREATE INDEX ix_user_activity_log_user_module ON user_activity_log (user_id, module_id, activity_type);

-- ============================================================
-- DOMAIN 6: GAMIFICATION
-- ============================================================

-- 23. xp_log (append-only)
CREATE TABLE xp_log (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id         UUID NOT NULL REFERENCES users (id),
    xp_amount       INTEGER NOT NULL,
    source          VARCHAR(30) NOT NULL,
    reference_id    UUID,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX ix_xp_log_user ON xp_log (user_id);
CREATE INDEX ix_xp_log_user_source ON xp_log (user_id, source);

-- 24. achievements
CREATE TABLE achievements (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    key             VARCHAR(100) NOT NULL,
    name            VARCHAR(255) NOT NULL,
    description     TEXT NOT NULL DEFAULT '',
    icon_url        TEXT,
    condition_type  VARCHAR(50) NOT NULL,
    threshold       INTEGER NOT NULL DEFAULT 0,
    xp_reward       INTEGER NOT NULL DEFAULT 50
);

CREATE UNIQUE INDEX uq_achievements_key ON achievements (key);

-- 25. user_achievements
CREATE TABLE user_achievements (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id         UUID NOT NULL REFERENCES users (id),
    achievement_id  UUID NOT NULL REFERENCES achievements (id),
    unlocked_at     TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX ix_user_achievements_user ON user_achievements (user_id);

-- 26. streak_log
CREATE TABLE streak_log (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id         UUID NOT NULL REFERENCES users (id),
    date            TIMESTAMPTZ NOT NULL,
    activity_count  INTEGER NOT NULL DEFAULT 0,
    streak_frozen   BOOLEAN NOT NULL DEFAULT FALSE
);

CREATE INDEX ix_streak_log_user ON streak_log (user_id);

-- ============================================================
-- HELPER: updated_at trigger function
-- ============================================================
CREATE OR REPLACE FUNCTION update_updated_at_column()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = NOW();
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

-- Apply auto-update trigger to all tables with updated_at
DO $$
DECLARE
    tbl TEXT;
BEGIN
    FOR tbl IN
        SELECT unnest(ARRAY[
            'organizations', 'users', 'student_profiles', 'batches',
            'subjects', 'modules', 'chunks', 'quizzes', 'flashcards',
            'feynman_prompts', 'assignments'
        ])
    LOOP
        EXECUTE format(
            'CREATE TRIGGER trg_%s_updated_at
             BEFORE UPDATE ON %I
             FOR EACH ROW EXECUTE FUNCTION update_updated_at_column()',
            tbl, tbl
        );
    END LOOP;
END;
$$;
```
