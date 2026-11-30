# JAMRIG — مواصفات المنتج الاحترافية والكود المرجعي

## 0. طبيعة هذا الملف

هذا الملف يصف JAMRIG كما يجب أن يصبح، ويحوّل الرؤية إلى عقود تنفيذية يستطيع AI أو فريق تطوير تحويلها إلى كود حقيقي دون إعادة اختراع المنتج. هو ليس ادعاءً بأن ملفًا واحدًا يغني عن آلاف أسطر الكود؛ بل هو **العقل المعماري** الذي يجب أن يحكم كل ملف وكلاس واختبار.

الوثيقة السابقة `JAMRIG_MASTER_EXECUTION_BLUEPRINT_AR.md` هي خطة التنفيذ المرحلية. هذا الملف هو مستوى أعلى: تعريف تجربة المنتج، نظام الأدوار الذكية، ساحة القرارات، نموذج الأدلة، محرك التخطيط، التصميم البصري، والصيغ البرمجية التي يجب أن يلتزم بها التنفيذ.

---

# 1. تعريف JAMRIG

JAMRIG ليس أداة قص تلقائي فقط. إنه **استوديو إنتاج فيديو ذكي محلي** يحوّل المادة الخام إلى منتج جاهز للنشر مع إبقاء الإنسان صاحب القرار النهائي.

المعادلة الأساسية:

```text
Raw Media
  -> Evidence Graph
  -> Multi-Agent Creative Council
  -> Debate / Critique / Reconciliation
  -> Human Review
  -> Deterministic Timeline
  -> Audio + Captions + Effects + Cover
  -> Quality Gate
  -> Platform Packages
```

الهدف ليس أن ينتج النظام أكبر عدد من المؤثرات، بل أن ينتج فيديو واضحًا، جذابًا، صادقًا، مفهومًا، ومناسبًا للجمهور والمنصة والفئة.

## الهوية

- Local-first.
- Arabic-first وEnglish-ready.
- قابل للمراجعة وليس صندوقًا أسود.
- محافظ على المصدر الأصلي.
- يعمل بالتدرج على أجهزة ضعيفة وقوية.
- يملك إصلاحًا واستئنافًا بدل حذف وإعادة تنزيل كل شيء.
- يتعامل مع AI كفريق أدوار، لا كنموذج واحد يقرر كل شيء.

---

# 2. ما الذي يميز JAMRIG عن المنافسين

## 2.1 ساحة التخطيط لا زر سحري

يعمل عدد من الأدوار الذكية على نفس مجموعة الأدلة. كل دور يقدّم اقتراحًا مستقلًا، ثم ينتقده دور آخر، ثم يراجع دور السلامة والجودة، ثم يدمج مدير الإخراج أفضل خطة.

الساحة تعرض للمستخدم:

- ماذا قال كل دور.
- ما الدليل الزمني.
- أين اختلفت الآراء.
- ما الذي تم رفضه ولماذا.
- ما الذي يحتاج موافقة بشرية.
- ما درجة الثقة.

## 2.2 فصل الفهم عن القرار عن التنفيذ

لا يسمح النظام لموديل الرؤية أن يكتب مباشرة إلى FFmpeg. ولا يسمح لنص SEO أن يصبح Overlay دون Evidence Guard. ولا يسمح لخطة المخرج بتجاوز Schema Validator.

```text
AI analysis != final decision
final decision != render command
render command != quality approval
```

## 2.3 جودة عربية حقيقية

JAMRIG يضع النص العربي، RTL، الخطوط، التوقيت، الدبلجة، والـsafe areas في قلب المنتج، لا كإضافة لاحقة.

## 2.4 إصلاح مكوّن واحد

إذا تعطل Whisper، يصلح Whisper فقط. إذا تعطل نموذج الرؤية، يستمر بمسار fallback. إذا فشل تحديث التطبيق، يعود إلى النسخة القديمة. لا تُمسح مشاريع المستخدم ولا النماذج السليمة.

---

# 3. مكونات المنتج الكبرى

```text
1. Project Hub
2. Media Ingest
3. Evidence Lab
4. AI Council Arena
5. Human Review Board
6. Smart Timeline
7. Caption & Translation Studio
8. Audio Lab
9. Visual Style Lab
10. Cover Studio
11. SEO & Publishing Lab
12. Render & Quality Center
13. Maintenance & Repair Center
```

كل مساحة لها مدخلات ومخرجات وحالة واضحة.

---

# 4. دورة العمل المثالية للمستخدم

## الخطوة 1 — مشروع جديد

المستخدم يضغط `New Project`، يحدد اللغة، الفئة، المنصة، ونمط الإخراج. يمكنه اختيار:

- Gaming.
- Talking Head.
- Podcast.
- Education.
- Business.
- Finance.
- Product Review.
- Travel.
- Food.
- General.

إذا لم يعرف المستخدم الفئة، يختار `Auto Detect`، ويظهر له سبب الترشيح.

## الخطوة 2 — إضافة المادة

يدعم فيديو واحدًا أو عدة مقاطع أو صوتًا منفصلًا أو صورًا للهوية. يفحص:

- الصيغة.
- المدة.
- الدقة.
- FPS.
- مسارات الصوت.
- الترميز.
- المساحة.
- صلاحية القراءة.

ينشئ Proxy اختياريًا للمعاينة ولا يغير المصدر.

## الخطوة 3 — الفهم

زر `Understand Media` يبدأ:

```text
Probe -> Audio Map -> Transcript -> Speakers -> Scenes -> Vision -> Context -> Category
```

النتيجة ليست مجرد JSON مخفي؛ تعرض في Evidence Lab مع timeline.

## الخطوة 4 — ساحة الأدوار

زر `Build Creative Plan` يطلق مجلس AI. يمكن للمستخدم رؤية كل دور أو اختيار الوضع السريع.

## الخطوة 5 — المراجعة

المستخدم يراجع:

- النص.
- الترجمة.
- المتحدثين.
- المقاطع المقترحة.
- العنوان.
- الغلاف.
- الصوت.
- التحذيرات.

## الخطوة 6 — المسودة

زر `Render Draft` ينتج نسخة منخفضة/متوسطة الجودة مع watermark اختياري، ثم يتيح المقارنة.

## الخطوة 7 — الإخراج النهائي

بعد اجتياز Quality Gate، يختار المستخدم المنصات والدقة، ثم `Render Final`.

## الخطوة 8 — حزمة النشر

تنتج:

- الفيديو.
- الغلاف.
- العنوان.
- الوصف.
- الوسوم.
- ملف captions.
- تقرير الأدلة.
- تقرير الجودة.

---

# 5. مجلس الذكاء الاصطناعي

## 5.1 الأدوار

### A. Media Analyst

يقرأ metadata ويحدد قدرات المصدر، دون تفسير إبداعي.

### B. Transcription Specialist

ينتج transcript مع اللغة والتوقيت والثقة، ويميز الكلام المختلط.

### C. Speaker & Audio Specialist

يحدد المتحدثين والطبقات الصوتية الممكنة. يصرح بوضوح إذا كان الفصل تقديريًا.

### D. Vision Analyst

يقرأ المشاهد والإطارات والنصوص البصرية والحركة، مع مصدر وثقة.

### E. Context Editor

يفهم بداية الفكرة وسياقها ونتيجتها، ويحدد ما لا يجوز حذفه.

### F. Audience Strategist

يحدد الجمهور وسبب المشاهدة ومستوى المعرفة المطلوب.

### G. Platform Strategist

يحوّل الخطة إلى متطلبات YouTube/TikTok/Instagram/Facebook دون تغيير الحقيقة.

### H. Hook Writer

يقترح افتتاحيات قصيرة مدعومة بالمحتوى.

### I. Story Editor

يحافظ على السياق والنتيجة ويمنع القص المضلل.

### J. Caption Designer

يحدد كثافة النص ومكانه وتقسيمه واللغة والخط.

### K. Audio Director

يوازن الكلام والموسيقى وصوت اللعبة والمؤثرات.

### L. Visual Director

يختار palette وخطوطًا وإيقاعًا ومؤثرات مناسبة للفئة.

### M. Cover Designer

ينشئ اقتراحات أغلفة بناءً على frame وأدلة النص.

### N. SEO Editor

ينشئ العنوان والوصف والكلمات المفتاحية من evidence فقط.

### O. Skeptic / Fact Checker

يحاول اكتشاف المبالغات والاختلاقات والمخاطر.

### P. Technical Director

يتحقق من قابلية تنفيذ الخطة عبر FFmpeg والقدرات المحلية.

### Q. Quality Director

يفحص الملفات بعد الرندر بصريًا وسمعيًا وبيانيًا.

### R. Executive Producer

يُنشئ الخطة النهائية ويحدد ما يحتاج موافقة المستخدم.

## 5.2 قواعد المجلس

- لا دور يكتب مباشرة على الملف النهائي.
- كل اقتراح له `evidence_refs`.
- أي خلاف مهم يدخل `debate`.
- أي قرار عالي المخاطر يحتاج human approval.
- إذا لم تتوفر أدلة كافية، يكتب الدور `unknown` بدل التخمين.
- لا تستخدم أدوارًا كثيرة على جهاز ضعيف في الوقت نفسه؛ التنفيذ متسلسل مع cache.

---

# 6. ساحة القرارات

## 6.1 نموذج القرار

```python
from dataclasses import dataclass, field
from typing import Literal

DecisionStatus = Literal[
    "proposed", "supported", "contested", "approved",
    "rejected", "needs_review", "blocked"
]

@dataclass
class EvidenceRef:
    ref_id: str
    kind: str                 # transcript, scene, frame, audio, manual
    start: float | None = None
    end: float | None = None
    excerpt: str = ""
    confidence: float = 0.0

@dataclass
class AgentProposal:
    proposal_id: str
    role: str
    title: str
    payload: dict
    evidence: list[EvidenceRef] = field(default_factory=list)
    confidence: float = 0.0
    risk_flags: list[str] = field(default_factory=list)
    status: DecisionStatus = "proposed"

@dataclass
class Debate:
    debate_id: str
    topic: str
    proposals: list[str]
    arguments_for: list[str]
    arguments_against: list[str]
    unresolved_questions: list[str]
    resolution: str | None = None

@dataclass
class CreativeDecision:
    decision_id: str
    area: str                  # cut, title, caption, audio, style, cover
    value: dict
    selected_proposal: str | None
    evidence: list[EvidenceRef]
    confidence: float
    approval_required: bool
    approved_by_user: bool = False
    status: DecisionStatus = "needs_review"
```

## 6.2 حالات القرار

```text
PROPOSED -> SUPPORTED
PROPOSED -> CONTESTED
CONTESTED -> APPROVED
CONTESTED -> REJECTED
SUPPORTED -> NEEDS_REVIEW
NEEDS_REVIEW -> APPROVED
NEEDS_REVIEW -> BLOCKED
```

أي قرار `blocked` يمنع final render فقط إذا كان حرجًا. القرارات الاختيارية لا توقف كل المشروع.

## 6.3 واجهة الساحة

تحتوي على أعمدة:

```text
Evidence | Proposals | Debate | Final Decision | Preview
```

عند الضغط على أي قرار، ينتقل playhead إلى موضع الدليل داخل الفيديو.

---

# 7. Evidence Graph

بدل تمرير نص طويل إلى كل دور، يبني النظام Graph موحدًا:

```python
@dataclass
class EvidenceGraph:
    media: dict
    transcript_segments: list[dict]
    speakers: list[dict]
    scenes: list[dict]
    audio_events: list[dict]
    visual_text: list[dict]
    topics: list[dict]
    claims: list[dict]
    constraints: list[dict]
```

## قواعد الأدلة

- كل عنوان يجب أن يشير إلى transcript أو scene أو manual input.
- كل overlay يجب أن يحمل نطاقًا زمنيًا.
- كل crop مهم يجب أن يحمل سببًا.
- كل قرار حذف يجب أن يذكر ما إذا كان الكلام مهمًا.
- كل claim مالي/طبي/تجاري يمر Fact Checker.
- لا تستخدم evidence قديمة بعد تغيير transcript دون إعادة حساب hash.

---

# 8. خطة المخرج الاحترافية

الخطة يجب أن تكون أكبر من `start/end` فقط.

```json
{
  "schema_version": 3,
  "project_id": "...",
  "source_duration": 120.5,
  "content_profile": "Gaming",
  "audience": {
    "primary": "...",
    "knowledge_level": "beginner"
  },
  "creative_thesis": "...",
  "outputs": [
    {
      "output_id": "promo_hook",
      "purpose": "stop_scroll",
      "source_ranges": [],
      "story_beats": [],
      "caption_style_id": "gaming_ar_01",
      "audio_mix_id": "energetic_voice_priority",
      "effect_stack": [],
      "cover_id": "cover_01",
      "title_candidates": [],
      "evidence_refs": [],
      "review_flags": []
    }
  ],
  "rejected_options": [],
  "approval_requirements": []
}
```

## story beats

```text
context
setup
trigger
escalation
payoff
reaction
call_to_action
```

لا يشترط وجود كل beat في كل فيديو، لكن Story لا يحذف `context` أو `payoff` إذا كانا موجودين ومهمين.

---

# 9. تصميم الفيديو

## 9.1 Style System

```python
@dataclass
class StyleSystem:
    style_id: str
    palette: dict[str, str]
    arabic_font: str
    latin_font: str
    title_size: int
    caption_size: int
    stroke_width: int
    shadow: dict
    safe_margins: dict
    caption_position: str
    transition_policy: str
    effect_policy: str
    logo_policy: dict
```

## 9.2 اختيار الألوان

الألوان ليست عشوائية. تستخرج من:

- Brand Kit.
- الفئة.
- الغلاف.
- إضاءة اللقطات.
- قابلية القراءة.

يجب اختبار contrast للنص والخلفية.

## 9.3 المؤثرات

لا يستخدم النظام effect لمجرد وجوده. كل effect يملك:

```json
{
  "effect_id": "punch_zoom",
  "when": "high_energy_payoff",
  "evidence": ["scene:7", "audio:energy:0.92"],
  "intensity": 0.35,
  "fallback": "none"
}
```

## 9.4 عدم الإفراط

قواعد افتراضية:

- لا أكثر من انتقال قوي كل 4–6 ثوانٍ.
- لا أكثر من طبقتي نص في اللحظة نفسها إلا بإذن القالب.
- لا يغطي الشعار faces أو HUD المهم.
- لا يستخدم Zoom على لقطة منخفضة الجودة.
- لا يستخدم Shake مع موضوع يحتاج قراءة.

---

# 10. Smart Timeline

بدل timeline مليء بعناصر مجهولة، استخدم Clips وTracks واضحة:

```python
@dataclass
class TimelineClip:
    clip_id: str
    source_id: str
    source_start: float
    source_end: float
    timeline_start: float
    timeline_end: float
    crop: dict
    speed: float = 1.0
    transitions_in: list[dict] = field(default_factory=list)
    transitions_out: list[dict] = field(default_factory=list)
    evidence_refs: list[str] = field(default_factory=list)

@dataclass
class TimelineTrack:
    track_id: str
    kind: str  # video, caption, voice, game_audio, music, sfx, overlay
    clips: list[TimelineClip]
    volume: float = 1.0
    enabled: bool = True
```

كل تعديل يدوي يجب أن يكون command قابلًا للتراجع:

```python
@dataclass
class EditCommand:
    command_id: str
    type: str
    before: dict
    after: dict
    author: str  # user or agent role
    timestamp: str
    reason: str
```

---

# 11. الصوت والدبلجة

## 11.1 ترتيب الأولوية

```text
speaker voice > important game event > music > ambience
```

لكن الترتيب قابل للتعديل حسب الفئة.

## 11.2 Audio Plan

```json
{
  "tracks": [
    {"id": "speaker_0", "kind": "voice", "gain_db": 0, "duck_target": "game"},
    {"id": "game_mix", "kind": "game", "gain_db": -8},
    {"id": "music", "kind": "music", "gain_db": -18},
    {"id": "dub_ar", "kind": "dub", "gain_db": -1}
  ],
  "ducking": {
    "enabled": true,
    "attack_ms": 80,
    "release_ms": 350,
    "depth_db": -10
  },
  "warnings": []
}
```

## 11.3 الفصل غير المثالي

إذا كان مصدر الصوت mixed track، يعرض النظام:

```text
Audio separation confidence: 0.54
Recommended action: review the voice/game balance manually
```

ولا يزعم وجود مسارات مستقلة حقيقية.

---

# 12. العربية والترجمة

## Arabic Text Pipeline

```text
raw transcript
  -> normalization
  -> punctuation
  -> translation candidate
  -> human review
  -> bidi shaping
  -> line breaking
  -> safe-area placement
  -> SRT/ASS/render
```

## Subtitle object

```json
{
  "id": "cap_001",
  "start": 4.2,
  "end": 6.9,
  "source": "...",
  "translation": "...",
  "display_text": "...",
  "direction": "rtl",
  "font": "NotoSansArabic-Bold",
  "max_lines": 2,
  "position": "bottom_safe",
  "review_status": "approved"
}
```

لا يسمح Final Render بترجمة غير مراجعة إذا كانت ثقة النموذج منخفضة أو ظهرت حروف غير مدعومة.

---

# 13. Cover Studio

## 13.1 طبقات الغلاف

```text
background frame
background treatment
subject emphasis
headline
supporting label
shape/accent
logo
brand mark
```

## 13.2 Cover Candidate

```python
@dataclass
class CoverCandidate:
    cover_id: str
    frame_time: float
    headline: str
    supporting_text: str
    layout: str
    palette: dict
    font_ar: str
    readability_score: float
    curiosity_score: float
    truthfulness_score: float
    evidence_refs: list[str]
```

## 13.3 التقييم

لا تختار الغلاف بناءً على clickbait فقط. الدرجات:

```text
readability 35%
truthfulness 30%
subject clarity 20%
brand fit 10%
curiosity 5%
```

---

# 14. SEO والنشر

## الوظائف

- Title Lab.
- Description Lab.
- Keyword Lab.
- Hashtag Lab.
- Platform adaptation.
- Evidence review.

## منع التضليل

```python
def approve_publish_text(candidate: dict, evidence: EvidenceGraph) -> tuple[bool, list[str]]:
    flags = []
    if not candidate.get("evidence_refs"):
        flags.append("no_evidence")
    if candidate.get("guaranteed_result"):
        flags.append("guaranteed_claim")
    if candidate.get("financial_advice"):
        flags.append("financial_advice_review_required")
    return not flags, flags
```

لا توجد وعود بالترتيب أو الانتشار. النظام يحسن الملاءمة والوضوح فقط.

---

# 15. محرك التنفيذ

## Rule

يجب أن يكون الذكاء خارج FFmpeg. FFmpeg ينفذ Timeline موثقة.

```python
class RenderPlanner:
    def build(self, timeline, audio_plan, caption_plan, style, capabilities):
        validated = validate_timeline(timeline)
        validate_audio(audio_plan, capabilities)
        validate_captions(caption_plan, style)
        return RenderPlan(
            video_filters=compile_video_filters(validated, style, capabilities),
            audio_filters=compile_audio_filters(audio_plan, capabilities),
            subtitles=compile_subtitles(caption_plan, style),
            warnings=collect_warnings(),
        )
```

## Quality Gate

بعد كل render:

- الملف موجود.
- يمكن لـ FFprobe قراءته.
- المدة ضمن tolerance.
- الدقة صحيحة.
- الصوت موجود عند الحاجة.
- لا يوجد black frame غير متوقع.
- subtitles غير فارغة عند تفعيلها.
- اللغة العربية قابلة للقراءة في sample frames.
- loudness ضمن الحدود.
- الحجم منطقي.

---

# 16. Architecture of resilience

## 16.1 Error categories

```python
class JamrigError(Exception): ...
class UserInputError(JamrigError): ...
class CapabilityError(JamrigError): ...
class DownloadError(JamrigError): ...
class ModelError(JamrigError): ...
class RenderError(JamrigError): ...
class ValidationError(JamrigError): ...
class RepairableError(JamrigError): ...
```

كل خطأ يملك:

```json
{
  "code": "WHISPER_PROGRESS_STREAM_MISSING",
  "stage": "whisper_download",
  "severity": "repairable",
  "user_message_ar": "...",
  "technical_message": "...",
  "suggested_action": "repair_whisper",
  "retryable": true,
  "safe_to_resume": true
}
```

## 16.2 Checkpoint contract

```json
{
  "stage": "transcribe",
  "input_hash": "...",
  "settings_hash": "...",
  "model": "large-v3-turbo",
  "outputs": ["transcript.json", "captions.srt"],
  "completed_at": "...",
  "status": "completed"
}
```

## 16.3 Repair

```python
class RepairManager:
    def diagnose(self) -> DiagnosticReport: ...
    def repair_whisper(self, mode="resume") -> RepairReport: ...
    def repair_model(self, model_name: str) -> RepairReport: ...
    def repair_runtime(self) -> RepairReport: ...
    def verify_all(self) -> DiagnosticReport: ...
```

الإصلاح:

1. يحدد المكون.
2. يحسب الملفات الصحيحة.
3. لا يحذف السليم.
4. ينزّل إلى temp.
5. يتحقق hash.
6. يستبدل ذريًا.
7. يسجل rollback.
8. يعيد الاختبار.

---

# 17. تثبيت Windows بالطريقة الصحيحة

## Bootstrap stages

```text
1. detect OS/architecture
2. detect permissions
3. detect disk
4. detect FFmpeg
5. detect Ollama
6. start Ollama
7. verify model inventory
8. repair/download missing models
9. verify Whisper
10. verify fonts
11. write setup state
12. launch studio
```

## أهم قاعدة

ملف Python خارج EXE لا يصلح EXE مجمعًا. كل إصلاح يجب أن يمر عبر:

```text
source fix -> tests -> Windows build -> clean install -> repair test -> release
```

## Whisper

لا تعتمد على `sys.stderr`. إذا كانت مكتبة التنزيل تحتاج stream، يمرر التطبيق كائنًا مضمونًا يملك `write` و`flush`. والأفضل تعطيل progress الداخلي إذا كان غير موثوق، واستخدام progress callback مستقل في GUI.

---

# 18. إدارة الموارد والنماذج

يجب ألا تعمل النماذج الكبيرة معًا على GPU محدود.

```python
with model_manager.loaded("vision") as vision:
    scenes = vision.analyze(...)
model_manager.unload("vision")

with model_manager.loaded("text") as planner:
    plan = planner.create(...)
model_manager.unload("text")
```

كل موديل يملك:

```json
{
  "name": "qwen3-vl:4b",
  "role": "vision",
  "min_disk_bytes": 0,
  "estimated_vram_bytes": 0,
  "optional": true,
  "fallback": "sampled_scene_heuristics"
}
```

---

# 19. أوضاع التشغيل

## Quick Mode

- فهم سريع.
- نموذج واحد عند الإمكان.
- تأثيرات محافظة.
- مناسب للمعاينة.

## Pro Mode

- مجلس كامل.
- تحليل صوت ورؤية.
- عدة اقتراحات.
- غلاف وSEO.
- draft ثم final.

## Offline Safe Mode

- يمنع كل الشبكة.
- يستخدم النماذج الموجودة فقط.
- يعرض ما هو مفقود.
- لا يفشل بسبب محاولة اتصال خارجي.

## Repair Mode

- لا يحرر الفيديو.
- يفحص ويصلح المكونات.
- يحافظ على المشاريع.

---

# 20. واجهات API داخلية

```python
class ProjectService:
    def create_project(self, request) -> Project: ...
    def import_media(self, project_id, paths) -> ImportReport: ...
    def analyze(self, project_id, options) -> AnalysisReport: ...
    def convene_council(self, project_id, options) -> CouncilReport: ...
    def approve_decision(self, project_id, decision_id) -> None: ...
    def render_draft(self, project_id, output_id) -> RenderReport: ...
    def render_final(self, project_id, request) -> RenderReport: ...
    def export_package(self, project_id) -> PublishPackage: ...

class MaintenanceService:
    def diagnose(self) -> DiagnosticReport: ...
    def repair(self, component: str) -> RepairReport: ...
    def update(self, channel: str) -> UpdateReport: ...
```

كل service يستعمل Event Bus:

```python
@dataclass
class ProgressEvent:
    project_id: str | None
    stage: str
    percent: float
    message_ar: str
    message_en: str
    can_cancel: bool
    severity: str = "info"
```

---

# 21. خطة الملفات الجديدة

```text
core/schemas.py
core/errors.py
core/events.py
core/checkpoints.py
core/diagnostics.py
core/security.py
engine/audio_analysis.py
engine/speaker_diarization.py
engine/voice_mix.py
engine/typography.py
engine/seo.py
engine/effects.py
engine/cover_design.py
engine/council.py
engine/evidence.py
engine/debate.py
engine/render_plan.py
engine/repair.py
engine/updater.py
app/application_controller.py
app/project_controller.py
app/workers.py
app/widgets/evidence_arena.py
app/widgets/smart_timeline.py
app/widgets/audio_mixer.py
app/widgets/cover_studio.py
app/widgets/maintenance_center.py
schemas/*.json
tests/unit/test_evidence.py
tests/unit/test_council.py
tests/unit/test_repair.py
tests/unit/test_rtl.py
tests/integration/test_whisper_resume.py
tests/windows/test_clean_install.ps1
```

لا تُنشئ كل الملفات فارغة. كل ملف جديد يجب أن يبدأ بعقدة واختبار أو wrapper مفيد.

---

# 22. ترتيب التنفيذ الذكي

## Sprint 1 — Reliability

- Error model.
- Logging.
- Checkpoints.
- Repair manager.
- Whisper fix.
- clean Windows build.

## Sprint 2 — Evidence

- Evidence Graph.
- transcript schema.
- scene schema.
- decision refs.
- report UI.

## Sprint 3 — Council

- roles.
- proposals.
- debate.
- executive reconciliation.
- human approval.

## Sprint 4 — Arabic and Audio

- RTL.
- typography.
- speaker/audio tracks.
- dubbing review.
- ducking.

## Sprint 5 — Timeline and Visuals

- smart timeline.
- styles.
- effects.
- logo.
- captions.

## Sprint 6 — Cover and Publishing

- Cover Studio.
- SEO evidence guard.
- platform packages.

## Sprint 7 — Production hardening

- Windows tests.
- update/rollback.
- performance.
- security.
- documentation.

---

# 23. معايير قياس الجودة

لا تقِس النجاح بعدد الأسطر أو النماذج المضافة فقط.

## Reliability

- 95% من أخطاء التثبيت الشائعة لها إصلاح واضح داخل التطبيق.
- كل مرحلة طويلة قابلة للاستئناف.
- لا يضيع مشروع بسبب فشل نموذج اختياري.

## Creative Quality

- كل مقطع له سبب ودليل.
- لا يقطع السياق المهم.
- المؤثرات لا تتغلب على المحتوى.
- الغلاف مقروء على الهاتف.

## Arabic Quality

- لا حروف منفصلة.
- لا اتجاه مقلوب.
- لا تداخل علامات الترقيم.
- caption timing ضمن tolerance.

## Audio Quality

- الكلام مفهوم.
- music/game لا يغطي voice.
- الدبلجة قابلة للإيقاف.
- التقدير غير الدقيق للفصل ظاهر للمستخدم.

## Performance

- لا تجمد الواجهة.
- الذاكرة مراقبة.
- النماذج unload بعد الدور.
- proxy للمعاينة.

---

# 24. ما يجب رفضه أثناء التنفيذ

ارفض أي تنفيذ يقوم بـ:

- حذف مجلدات المستخدم كحل افتراضي.
- إعادة تنزيل كل النماذج عند فشل نموذج واحد.
- اعتبار تعديل المصدر إصلاحًا لنسخة EXE قديمة.
- استخدام API سحابي للفيديو دون موافقة.
- كتابة كلمات SEO غير موجودة في الفيديو.
- ترجمة أو دبلجة دون حفظ الأصل.
- استخدام خط عربي غير مختبر.
- خلط صوت اللعبة والمتحدث دون تحذير.
- تنفيذ كل قرارات AI دون مراجعة.
- إخفاء fallback كأنه تحليل أصلي.
- تقديم مؤثرات كثيرة بلا هدف.
- بناء واجهة جميلة لا يمكن استئنافها أو إصلاحها.

---

# 25. مخرجات كل AI منفذ

بعد كل مهمة يجب أن يكتب:

```text
1. ما الذي قرأته.
2. ما الذي غيرته.
3. لماذا غيرته.
4. الاختبارات التي أضفتها.
5. الاختبارات التي شغلتها.
6. الملفات التي لم تستطع اختبارها.
7. المخاطر المتبقية.
8. طريقة التشغيل.
9. طريقة التراجع.
```

لا تقبل عبارة `تم الإصلاح` دون دليل اختبار أو شرح واضح لنسخة البناء.

---

# 26. برومبت تنفيذي نهائي

```text
أنت قائد تطوير JAMRIG. اقرأ أولًا:
- README.md
- docs/IMPLEMENTATION_STATUS.md
- docs/JAMRIG_MASTER_EXECUTION_BLUEPRINT_AR.md
- docs/JAMRIG_PRODUCT_MASTER_SPEC_AR.md

نفذ المنتج على مراحل Reliability ثم Evidence ثم Council ثم Arabic/Audio ثم Timeline ثم Cover/SEO ثم Production Hardening.

لا تعدّل عشوائيًا. لكل مرحلة:
1. افحص الكود الحالي.
2. أضف schema أو interface.
3. أضف اختبارًا يفشل قبل الإصلاح.
4. نفّذ الإصلاح.
5. شغّل الاختبار.
6. شغّل regressions.
7. حدّث الوثائق.
8. اذكر القيود.

عامل AI كفريق أدوار داخل Evidence Graph. كل اقتراح يحتاج evidence، confidence، risk flags، وhuman review عندما يلزم. لا تدع أي موديل يكتب مباشرة إلى FFmpeg. استخدم Render Planner حتميًا وQuality Gate بعد الرندر.

احفظ المصدر الأصلي. لا تحذف مشاريع المستخدم. اجعل Repair وUpdate وRollback جزءًا من المنتج، لا تعليمات خارجية. عالج Whisper وGUI بدون stderr وHugging Face progress كأولوية، ثم ابنِ Windows EXE جديدًا واختبره من clean install.

اجعل العربية RTL حقيقية، والدبلجة والصوت والـgame audio طبقات مستقلة قدر الإمكان، وكن صادقًا عندما يكون الفصل تقديريًا. لا تختلق كلمات بحث أو ادعاءات. اجعل الغلاف والنص والمؤثرات نابعة من الفئة والأدلة، مع أسلوب احترافي محافظ.

لا تعتبر المهمة منتهية حتى تمر اختبارات Linux وWindows، وتعمل إعادة المحاولة والإصلاح والاستئناف والتحديث والرجوع للخلف.
```

---

# 27. الخلاصة

قوة JAMRIG المستقبلية لن تأتي من إضافة موديل واحد أو مؤثرات كثيرة. ستأتي من الجمع بين:

```text
فهم عميق
+ أدوار متخصصة
+ نقاش ومراجعة
+ أدلة قابلة للتتبع
+ عربية سليمة
+ صوت مفهوم
+ تصميم محافظ واحترافي
+ رندر حتمي
+ إصلاح واستئناف وتحديث
```

هذا هو الفارق بين أداة تنتج فيديو آليًا، ومنصة إنتاج يمكن الوثوق بها.


--- ملحق خارطة التنفيذ المرحلية ---

# JAMRIG — وثيقة التنفيذ الرئيسية

## تعليمات التسليم إلى AI المنفّذ

هذه الوثيقة هي المصدر التنفيذي الأساسي لتطوير مستودع `jamrig`. يجب على AI المنفّذ قراءة المستودع أولًا، ثم تنفيذ الخطة بالترتيب، وعدم اختراع بنية جديدة أو حذف أجزاء تعمل إلا بعد توثيق السبب وإضافة اختبار بديل.

المطلوب ليس بناء نموذج أولي سريع، بل تحويل النسخة الحالية إلى تطبيق إنتاجي مستقر يحافظ على هوية JAMRIG: **استوديو فيديو محلي أولًا، عربي/إنجليزي، يعمل على Windows، ويستخدم الذكاء الاصطناعي لفهم الفيديو واتخاذ قرارات تحرير قابلة للمراجعة**.

يجب اعتبار كل مخرجات الذكاء الاصطناعي اقتراحات قابلة للتحقق، وليس حقائق مطلقة. لا يجوز أن يضيف النظام ادعاءات أو كلمات بحث أو مشاهد أو أرقامًا غير موجودة في المادة الأصلية.

---

## 1. قراءة الوضع الحالي قبل أي تعديل

المستودع الحالي يحتوي على:

- `app/gui.py`: واجهة PySide6 ثنائية اللغة.
- `app/cli.py`: واجهة أوامر `doctor`, `analyze`, `process`.
- `engine/pipeline.py`: خط المعالجة الأساسي.
- `engine/first_run.py`: تثبيت Ollama والنماذج وأوزان Whisper.
- `engine/local_models.py`: عميل Ollama المحلي وكتالوج النماذج.
- `engine/transcribe.py`: تفريغ Whisper وملفات SRT.
- `engine/translation.py`: الترجمة وإعداد النصوص.
- `engine/dubbing.py`: الدبلجة باستخدام أصوات Windows.
- `engine/vision.py` و`engine/understanding.py`: تحليل المشاهد.
- `engine/director.py`: خطة المخرج والتحقق من نطاقات القص.
- `engine/render.py` و`engine/promo_render.py`: الرندر عبر FFmpeg.
- `engine/output_planner.py`: تخطيط المخرجات الأربع.
- `engine/brain_report.py`: التقرير الذكي.
- `engine/project_memory.py`: ذاكرة المشاريع SQLite.
- `engine/quality.py`: فحص جودة الملفات.
- `engine/audio_censor.py`: تغطية الكلمات المحظورة.
- `engine/creative_profiles.py`: فئات Gaming وFinance وBusiness وغيرها.
- `engine/library.py`: المكتبة التحريرية.
- `tests/`: اختبارات وحدات وخط معالجة.

النسخة الحالية Beta وتنفّذ: التفريغ، إزالة الصمت، تحليل المشاهد الاختياري، خطة المخرج، ثلاثة مقاطع قصيرة، نسخة أصلية كاملة، ترجمة، دبلجة، رقابة صوتية، شعار ونغمة بداية، وتصدير منصات.

الحدود الحالية التي يجب ألا تُخفى:

1. المثبت الحالي يحتاج نظام إصلاح أقوى؛ فشل تنزيل Whisper ظهر في واجهة Windows برسالة `NoneType object has no attribute 'write'`.
2. استبدال ملف Python لا يصلح نسخة EXE مجمعة ما لم تُبنَ الحزمة من جديد.
3. لا يوجد حاليًا محرر زمني بصري كامل مثل CapCut.
4. لا توجد بعد طبقة تصميم غلاف احترافية مثل Canva.
5. لا يوجد فصل صوتي موثوق بين صوت اللعبة وصوت اللاعب.
6. المؤثرات والانتقالات والهوية البصرية محدودة.
7. اختبارات Windows وGPU وبيئة تثبيت نظيفة غير مكتملة.

---

## 2. الرؤية النهائية للمنتج

JAMRIG هو تطبيق Windows احترافي من ثلاث طبقات:

### 2.1 طبقة الاستيراد والفهم

يستورد فيديو أو عدة فيديوهات، ويقرأ الصوت والصورة والبيانات الوصفية، ثم يبني مشروعًا قابلًا للتحرير. يفهم النظام:

- الكلام المنطوق واللغة واللهجة.
- المتحدثين وتغيراتهم الزمنية.
- صوت اللعبة أو الخلفية أو الموسيقى.
- المشاهد، الأشخاص، الوجوه، النصوص الظاهرة، الحركة، والأحداث المهمة.
- فترات الصمت والضوضاء والتكرار.
- الموضوع والفئة والجمهور والمنصة المستهدفة.
- الكلمات والعبارات التي يمكن استخدامها في العنوان والغلاف والنص الظاهر، بشرط أن تكون مدعومة بالمحتوى.

### 2.2 طبقة القرار الإبداعي

تولّد خططًا منفصلة وقابلة للمراجعة لـ:

- الفيديو الكامل.
- مقطع Hook سريع.
- مقطع Promo مستقل.
- مقطع Story يحافظ على السياق والنتيجة.
- Shorts/Reels/TikTok.
- غلاف/Thumbnail لكل منصة.
- العنوان والوصف والوسوم والكلمات المفتاحية.
- لغة النص والصوت والترجمة.
- الإيقاع، الألوان، الخطوط، الانتقالات، والمؤثرات.

كل قرار يجب أن يحمل:

- المصدر الزمني.
- الدليل الذي اعتمد عليه.
- درجة الثقة.
- إمكانية التراجع.
- سبب القرار بلغة بسيطة.

### 2.3 طبقة التنفيذ والرندر

تنفّذ الخطة بشكل حتمي عبر FFmpeg وموارد محلية، وتنتج ملفات قابلة للفحص. لا يجوز أن يفشل الرندر كله بسبب مرحلة اختيارية مثل الرؤية أو الترجمة؛ يجب استخدام fallback واضح، وإظهار التحذير، والاستمرار بالمراحل الآمنة.

---

## 3. مبادئ تنفيذ غير قابلة للتفاوض

1. **المصدر الأصلي مقدس:** لا يُعدّل أو يُعاد ترميزه. أي نسخة معالجة تذهب إلى ملف جديد.
2. **Local-first:** Ollama وWhisper والموديلات تعمل محليًا، ولا يُرسل الفيديو أو الصوت إلى خدمة خارجية دون اختيار صريح من المستخدم.
3. **الخصوصية:** كل اتصال خارجي يجب أن يكون ظاهرًا ومبررًا، مع منع عناوين Ollama غير المحلية افتراضيًا.
4. **كل ميزة اختيارية:** غياب GPU أو نموذج رؤية لا يمنع معالجة الفيديو الأساسية.
5. **لا ادعاءات مخترعة:** العنوان والـSEO والكتابة على الفيديو يجب أن تستند إلى التفريغ أو الأدلة البصرية.
6. **العربية مواطن درجة أولى:** RTL، الخطوط العربية، علامات الترقيم، تشكيل اختياري، كسر الأسطر، ومحاذاة النص يجب اختبارها فعليًا.
7. **الإصلاح دون إعادة تنزيل كامل:** زر Repair/Update يعالج المكون المتعطل فقط، ويتحقق من الملفات الموجودة بالـhash والحجم.
8. **كل مهمة قابلة للاستئناف:** يجب حفظ checkpoint بعد كل مرحلة.
9. **كل AI output يمر بمدقق schema وpolicy قبل استخدامه في الرندر.**
10. **لا واجهات تجمد المستخدم:** كل عملية طويلة تعمل في Worker/Process مع تقدم وإلغاء آمن.
11. **النسخ والإصدارات واضحة:** كل تقرير يذكر إصدار التطبيق، إصدار الموديل، إعداداته، ونظام التشغيل.
12. **لا تغيير صامت لسلوك المستخدم:** أي قص أو ترجمة أو دبلجة أو رقابة يجب أن يظهر في خطة قبل التنفيذ أو في سجل واضح.

---

## 4. المعمارية المستهدفة

أضف طبقة خدمات واضحة فوق الوحدات الحالية بدل وضع كل شيء في `pipeline.py`.

```text
app/
  gui.py
  cli.py
  application_controller.py
  project_controller.py
  workers.py
  view_models.py
  dialogs/
  widgets/

core/
  schemas.py
  errors.py
  events.py
  paths.py
  logging.py
  checkpoints.py
  security.py
  capabilities.py

engine/
  import_service.py
  media.py
  audio_analysis.py
  speaker_diarization.py
  transcribe.py
  translation.py
  dubbing.py
  voice_mix.py
  vision.py
  understanding.py
  director.py
  creative_profiles.py
  seo.py
  typography.py
  effects.py
  cover_design.py
  timeline.py
  render.py
  promo_render.py
  quality.py
  pipeline.py
  updater.py
  repair.py
  project_memory.py

assets/
  fonts/
  effects/
  transitions/
  audio/
  templates/

installer/
  bootstrap/
  checks/
  repair/
  build_windows.ps1
  install_windows.ps1

schemas/
  project.schema.json
  analysis.schema.json
  director-plan.schema.json
  timeline.schema.json
  cover.schema.json
  repair-report.schema.json

tests/
  unit/
  integration/
  fixtures/
  windows/
```

لا تنقل الملفات الحالية عشوائيًا في أول مرحلة. نفّذ طبقات جديدة تدريجيًا، وأبقِ wrappers للتوافق مع الدوال الحالية.

---

## 5. نموذج بيانات المشروع

أنشئ مجلد مشروع مستقل يحتوي على:

```text
ProjectName/
  project.jamrig.json
  source/
  proxies/
  analysis/
    media.json
    transcript.json
    speakers.json
    scenes.json
    audio_layers.json
    evidence.json
  plans/
    director_plan.json
    timeline_plan.json
    caption_plan.json
    seo_plan.json
    cover_plan.json
  assets/
    logos/
    fonts/
    music/
    sfx/
  renders/
    drafts/
    final/
  captions/
  covers/
  reports/
  cache/
  checkpoints/
  logs/
```

`project.jamrig.json` يجب أن يحتوي على:

```json
{
  "schema_version": 2,
  "app_version": "...",
  "project_id": "uuid",
  "created_at": "ISO-8601",
  "updated_at": "ISO-8601",
  "source_files": [],
  "language": {"ui": "ar", "spoken": "auto", "caption": "source"},
  "platforms": ["youtube", "tiktok", "instagram"],
  "profile": "Gaming",
  "settings": {},
  "capabilities": {},
  "checkpoints": {},
  "last_error": null
}
```

أي schema يتغير يجب أن يملك migration version، ولا يجوز كسر مشروع قديم.

---

## 6. خط المعالجة الكامل

نفّذ مراحل `PipelineStage` موحّدة:

```text
IMPORT
PROBE
PROXY
AUDIO_EXTRACT
AUDIO_SEPARATE
TRANSCRIBE
DIARIZE
SCENE_DETECT
VISION_ANALYSIS
CONTEXT_ANALYSIS
PROFILE_DETECTION
DIRECTOR_PLAN
SEO_PLAN
CAPTION_PLAN
COVER_PLAN
USER_REVIEW
TIMELINE_BUILD
VOICE_TRANSLATION
VOICE_MIX
EFFECTS
RENDER_DRAFT
QUALITY_GATE
RENDER_FINAL
WRITE_REPORTS
CLEANUP
```

كل مرحلة يجب أن تعيد:

```python
StageResult(
    status="completed|partial|skipped|failed",
    outputs=[],
    warnings=[],
    errors=[],
    metrics={},
    next_action="...",
)
```

إذا فشلت مرحلة اختيارية، لا تُسجّل `failed` للمشروع كله. مثال: فشل نموذج الرؤية يؤدي إلى `VISION_ANALYSIS=partial` ويستخدم تحليلًا احتياطيًا قائمًا على الصوت والتغييرات البصرية.

كل مرحلة تحفظ:

```text
checkpoints/<stage>.json
```

مع hash للمدخلات والإعدادات والموديل. عند إعادة المحاولة، يعاد تنفيذ المرحلة المتضررة فقط.

---

## 7. معالجة الصوت المتقدمة

هذه أولوية عالية لأن المستخدم يريد التفريق بين صوت اللعبة وصوت اللاعب.

### 7.1 الطبقات الصوتية

أنشئ `engine/audio_analysis.py` و`engine/voice_mix.py` مع طبقات:

- `voice`: صوت المتحدث.
- `game`: صوت اللعبة أو سطح المكتب.
- `music`: موسيقى الخلفية.
- `sfx`: مؤثرات.
- `noise`: ضوضاء.
- `unknown`: غير مصنف.

الواقع التقني: لا يمكن ضمان فصل مثالي من ملف صوتي واحد. لذلك يجب دعم مستويين:

1. **المستوى الأفضل:** إذا كان الفيديو يحتوي على مسارات صوت متعددة، اقرأها وافصلها مباشرة.
2. **المستوى الاحتياطي:** استخدم نموذج فصل صوتي محلي اختياري، ثم اعرض درجة ثقة واطلب مراجعة.

لا تدّعِ أن صوت اللعبة فُصل بدقة إذا لم توجد مسارات مستقلة.

### 7.2 التحكم في المزج

أضف Mixer بواجهة:

- Volume وMute لكل طبقة.
- Ducking لصوت اللعبة عند كلام اللاعب.
- Noise gate.
- Compressor/Limiter.
- Fade in/out.
- إزالة صمت قابلة للتحكم.
- معاينة قبل/بعد.
- إعادة ضبط.

احفظ كل تغيير كقرار في timeline وليس كتحويل مدمر.

### 7.3 الدبلجة

الدبلجة يجب أن:

- تستخدم النص المترجم المعتمد فقط.
- تحافظ على توقيت الجمل قدر الإمكان.
- تضبط السرعة ضمن حدود طبيعية.
- لا تغطي صوت اللعبة بالكامل.
- تتيح اختيار صوت Windows أو صوت محلي.
- تحفظ track مستقلًا قبل المزج.
- تعرض تحذيرًا إذا كان النص أطول من المساحة الزمنية.

---

## 8. التفريغ، المتحدثون، التدقيق والسياق

طوّر `transcribe.py` إلى نتائج تشمل:

```json
{
  "segment_id": "...",
  "start": 0.0,
  "end": 1.2,
  "text": "...",
  "language": "ar",
  "speaker": "speaker_0",
  "confidence": 0.91,
  "words": [],
  "review_flags": []
}
```

أضف:

- تصحيح أسماء وعبارات متكررة بقاموس المشروع.
- اكتشاف الكلام المختلط عربي/إنجليزي.
- تمييز الكلام عن الضوضاء.
- تمييز الكلام الموجه للجمهور من الكلام الجانبي.
- مراجعة يدوية للنص مع إعادة تصدير SRT.
- عدم تعديل كلام المصدر تلقائيًا دون إظهار النص الأصلي.
- مقارنة النص المترجم بالنص الأصلي.
- علامات عدم اليقين، لا تخفِها.

---

## 9. العربية، الخطوط، والترجمة على الفيديو

أنشئ `engine/typography.py` واستخدم معالجة RTL صحيحة مع اختبار عملي عبر FFmpeg/libass أو مسار رندر نصوص يدعم العربية.

### المطلوب

- Arabic shaping.
- RTL وBiDi.
- فصل الكلمات وعدم تقطيع الحروف.
- ضبط اتجاه علامات الترقيم والأرقام.
- خطوط عربية مرخصة ومضمّنة أو موثقة.
- fallback واضح إذا لم يوجد الخط.
- أوزان Regular/Bold/Black.
- حد أقصى لعدد الكلمات في السطر.
- تقسيم الجملة بناءً على المعنى والتوقيت وليس عدد الحروف فقط.
- مواضع مختلفة للنص حسب المنصة.
- Safe areas للفيديو العمودي.
- نص قابل للقراءة فوق لقطات فاتحة وداكنة.
- Stroke/Shadow/Background box مع إمكانية التحكم.
- معاينة حقيقية قبل الرندر.

كل ترجمة يجب أن تحفظ:

```text
source_text
translated_text
source_language
target_language
translation_model
confidence
review_status
```

لا تضع نصًا عربيًا في SRT قبل اختبار ظهور الحروف العربية فعليًا في فيديو تجريبي.

---

## 10. الرؤية والفهم والسياق

`vision.py` يجب أن يدعم:

- استخراج إطارات ممثلة بدل إرسال كل الإطارات للموديل.
- اكتشاف تغير المشهد.
- وصف بصري محدود بالدليل.
- OCR للنصوص الظاهرة عند توفره.
- اكتشاف عناصر مهمة للعبة أو الوجه أو المنتج.
- درجة ثقة.
- مصدر النتيجة: `vision_model`, `ocr`, `fallback`, `manual`.

خطة المخرج لا تستخدم وصفًا غير موثوق وحده. يجب أن تدمج:

```text
transcript evidence
scene evidence
audio energy
timing
profile rules
user choices
```

خطة المخرج يجب أن تمنع:

- نطاقات زمنية خارج الفيديو.
- تداخل المقاطع القصيرة.
- كلمات بحث غير موجودة.
- عناوين مضللة.
- تحويل تعليق مالي إلى توصية شراء/بيع.
- حذف سياق ضروري.
- إضافة أحداث لم تحدث.

---

## 11. الفئات والقوالب الإبداعية

حافظ على `creative_profiles.py` وأضف قوالب قابلة للتحرير للفئات:

- Gaming.
- Finance.
- Business.
- Technology.
- Education.
- Entertainment.
- Sports.
- Health.
- Travel.
- Food.
- General.

كل فئة تحدد:

- أسلوب Hook.
- طول المقاطع.
- قواعد السياق.
- ألوان افتراضية.
- الخطوط المقترحة.
- كثافة النص.
- نوع الغلاف.
- نوع المؤثرات.
- كلمات يجب تجنبها.
- سياسة الادعاءات.

اجعل القوالب JSON قابلة للتعديل دون تعديل Python.

---

## 12. تجربة المستخدم وتصميم قريب من CapCut

لا تنسخ هوية CapCut أو أصوله. استلهم سهولة الاستخدام فقط.

الواجهة الرئيسية المقترحة:

1. **Home / المشاريع:** إنشاء مشروع، فتح مشروع، آخر المشاريع، حالة المشروع.
2. **Import:** سحب الفيديو، اختيار الملفات، عرض الحجم والمدة واللغة.
3. **Understand:** بطاقة التفريغ، المشاهد، المتحدثين، الصوت، الفئة.
4. **Plan:** خطة المخرج، المقاطع المقترحة، العناوين، النصوص، الغلاف.
5. **Edit:** معاينة مع timeline أو story strips، قص، نص، صوت، شعار، مؤثرات.
6. **Captions:** محرر نصي مع عرض عربي/إنجليزي وتوقيت.
7. **Audio Mixer:** طبقات الصوت وducking.
8. **Cover Studio:** تصميم الغلاف.
9. **Export:** المنصة والدقة والملفات المطلوبة.
10. **Reports:** التحذيرات، الجودة، الأدلة، التحديث والإصلاح.

أهم عناصر السلاسة:

- زر واحد `Analyze` للفهم.
- زر واحد `Create Draft` لإنشاء مسودة.
- زر واضح `Review Required` لا يخفي القرارات.
- زر `Render Final` لا يعمل إذا كانت أخطاء حرجة غير محلولة.
- إلغاء آمن.
- استئناف.
- سجل قابل للنسخ.
- زر `Open Output Folder`.
- إشعار واضح عند استخدام fallback.

---

## 13. تصميم الغلاف مثل Canva دون نسخ Canva

أنشئ `engine/cover_design.py` وواجهة `Cover Studio`.

### الوظائف

- اختيار frame أو صورة مخصصة.
- إزالة الخلفية اختيارية محليًا.
- قص وZoom وBlur للخلفية.
- طبقات نص متعددة.
- عناوين عربية وإنجليزية.
- ألوان وهوية العلامة.
- أشكال وخطوط وأسهم ودوائر.
- تدرج أو overlay لتحسين القراءة.
- قوالب بحسب الفئة والمنصة.
- safe areas.
- تصدير PNG/JPG بجودة عالية.
- حفظ كل غلاف كـ JSON قابل لإعادة التحرير.
- توليد 3–5 اقتراحات، مع سبب اختيار كل اقتراح.

كل نص غلاف يجب أن يأتي من `evidence` أو يكون مدخلًا يدويًا من المستخدم. لا تستخدم clickbait غير مدعوم.

---

## 14. الكلمات والعناوين والبحث

أضف `engine/seo.py` لإنتاج:

- 3 عناوين بديلة.
- وصف قصير وطويل.
- كلمات مفتاحية.
- Hashtags.
- Hook text.
- نص الغلاف.

كل اقتراح يحتوي على:

```json
{
  "text": "...",
  "source_evidence": ["transcript:seg_12", "scene:4"],
  "confidence": 0.82,
  "risk_flags": [],
  "user_approved": false
}
```

يجب أن يرفض النظام أو يعلّم:

- وعودًا مضمونة.
- أرقامًا غير موجودة.
- ادعاءات طبية أو مالية خطرة.
- كلمات لا علاقة لها بالفيديو.
- تكرارًا مزعجًا للكلمات المفتاحية.

لا تعد المستخدم بتحسين ترتيب Google أو YouTube.

---

## 15. المؤثرات والانتقالات

أضف طبقة Effects آمنة وقابلة للتعطيل:

- Fade.
- Cross dissolve.
- Zoom بسيط.
- Speed ramp محدود.
- Blur transition.
- Highlight.
- Color adjustment.
- Film grain اختياري.
- Auto duck.
- Subtitle emphasis.

كل effect يجب أن يملك:

```text
id
version
parameters
supported_formats
resource_paths
fallback
```

إذا كان المؤثر غير مدعوم أو فشل، استخدم fallback ولا تفشل كل عملية التصدير.

لا تستخدم مؤثرات كثيرة تلقائيًا. القرار يعتمد على الفئة والإيقاع والدليل.

---

## 16. الشعار والهوية

أضف Brand Kit داخل المشروع:

```json
{
  "logo": "...",
  "primary_color": "#...",
  "secondary_color": "#...",
  "accent_color": "#...",
  "font_ar": "...",
  "font_en": "...",
  "default_position": "top_right",
  "default_opacity": 0.85
}
```

يجب دعم:

- PNG شفاف وSVG إن أمكن.
- مواضع مختلفة.
- هامش آمن.
- شفافية وحجم.
- تطبيق على المقاطع القصيرة فقط أو كل المخرجات بناءً على اختيار المستخدم.
- عدم تغيير Full Original إلا بإذن صريح.

---

## 17. المثبت والإصلاح والتحديث

هذه أهم أولوية عملية.

### 17.1 لا تستخدم تنزيلًا هشًا

في `first_run.py`:

- لا تعتمد على `sys.stderr` في تطبيق GUI.
- لا تمرر progress stream يساوي `None`.
- عطّل progress bar الداخلي لمكتبة Hugging Face إذا كان يسبب فشلًا، واستخدم callback داخليًا آمنًا.
- تعامل مع `ConnectionError`, `Timeout`, HTTP 408/425/429/5xx.
- سجّل الخطأ الكامل في `first-run.log`.
- لا تعرض للمستخدم عبارة عامة فقط.
- خزّن checkpoint لكل ملف.
- استأنف الملف الناقص بدل تنزيل كل المجلد.

### 17.2 زر Repair/Update داخل التطبيق

أضف شاشة `Maintenance` بها:

- فحص الصحة.
- فحص Ollama.
- فحص كل نموذج بالاسم والحجم والhash.
- فحص Whisper.
- فحص FFmpeg وFFprobe.
- فحص Python/runtime.
- فحص الخطوط.
- فحص الصلاحيات والمساحة.
- زر `Repair Whisper Only`.
- زر `Repair Model Only`.
- زر `Repair FFmpeg Only`.
- زر `Update Application`.
- زر `Open Logs`.
- زر `Copy Diagnostic Report`.

### 17.3 سياسة الإصلاح

لا تحذف:

- مشاريع المستخدم.
- الفيديوهات الأصلية.
- التصديرات.
- النماذج السليمة.
- ملفات الإعدادات السليمة.

الإصلاح يكتب إلى مجلد مؤقت، يتحقق من hash، ثم يستبدل الملف ذريًا. إذا فشل، يعود للنسخة القديمة.

### 17.4 تحديث التطبيق

استخدم:

```text
manifest.json
version
channel
sha256
size
url
minimum_os
release_notes
```

الخطوات:

1. قراءة manifest رسمي عبر HTTPS.
2. التحقق من التوقيع أو SHA-256.
3. تنزيل updater منفصل.
4. إغلاق التطبيق بأمان.
5. أخذ backup للإعدادات.
6. تثبيت النسخة الجديدة بجانب القديمة.
7. تشغيل smoke test.
8. العودة تلقائيًا إذا فشل التشغيل.
9. إبقاء log للتحديث.

لا تجعل التطبيق ينفذ PowerShell عشوائيًا من الإنترنت. أي script يجب أن يكون مضمّنًا وموقعًا ومتحققًا منه.

---

## 18. إصلاح خطأ Whisper الحالي بشكل نهائي

نفّذ بالترتيب:

1. أضف اختبارًا يحاكي `sys.stderr=None`.
2. أضف اختبارًا يحاكي Hugging Face progress object بدون stream.
3. اجعل تنزيل Whisper لا يعتمد على `tqdm` للكتابة.
4. استخدم downloader داخليًا بسيطًا أو `snapshot_download` بدون progress مخصص، مع callback آمن إن أمكن.
5. تحقق من الملف المؤقت ثم انقله ذريًا.
6. استخرج السبب الحقيقي من exception chain وليس `str(exc)` فقط.
7. اكتب `failed_stage`, `exception_type`, `traceback`, `retry_count`, `partial_files`.
8. ابنِ Windows EXE جديدًا؛ تعديل ملف داخل repository لا يعدّل EXE قديمًا.
9. اختبر EXE على Windows نظيف.
10. اختبر زر Retry وRepair بعد قطع الإنترنت ثم إعادته.

معايير النجاح:

- لا تظهر `NoneType write`.
- إذا انقطع الإنترنت، يظهر `retrying` ويستأنف.
- إذا كان ملف واحد مكتملًا، لا يعاد تنزيله.
- إذا كانت الملفات تالفة، يعاد تنزيل الملف التالف فقط.
- إذا كانت المساحة غير كافية، تظهر المساحة المطلوبة والمتاحة والمسار.
- إذا فشل Hugging Face، يظهر رابط/سبب قابل للفهم.

---

## 19. الاختبارات المطلوبة

### Unit tests

- schemas وmigrations.
- RTL shaping.
- تقسيم SRT.
- التوقيت بعد إزالة الصمت.
- نطاقات المقاطع وعدم التداخل.
- SEO evidence guard.
- audio layer classification.
- repair hash validation.
- update rollback.
- `sys.stderr=None`.
- downloader retry.
- path handling Windows.
- Unicode filenames.

### Integration tests

- فيديو قصير عربي.
- فيديو إنجليزي.
- فيديو مختلط.
- فيديو بلا صوت.
- فيديو بمسارات صوت متعددة.
- فيديو رأسي وأفقي.
- ملف شعار شفاف.
- خط عربي.
- نموذج Ollama غائب.
- نموذج Ollama يعمل.
- Whisper partial download.
- انقطاع الشبكة.
- امتلاء القرص.

### Windows acceptance

- Windows 10 x64.
- Windows 11 x64.
- مسار تثبيت يحوي مسافات.
- حساب مستخدم غير إداري.
- تشغيل بدون Terminal.
- antivirus/SmartScreen warning موثق.
- clean install.
- upgrade install.
- repair after failed install.
- uninstall لا يحذف مشاريع المستخدم.

لا تعتبر الإصدار جاهزًا لمجرد نجاح `pytest` على Linux.

---

## 20. المراحل التنفيذية الإلزامية

### المرحلة 0 — تثبيت الواقع

- تشغيل الاختبارات الحالية.
- توثيق الإصدارات.
- إنشاء `docs/KNOWN_ISSUES_AR.md`.
- إصلاح خطأ Whisper وبناء اختبار له.
- عدم إضافة UI كبير قبل استقرار التثبيت.

### المرحلة 1 — محرك المشاريع والـcheckpoints

- `project.jamrig.json`.
- migrations.
- checkpoints.
- logs.
- diagnostic report.
- تشغيل pipeline من خلال controller.

### المرحلة 2 — الصوت والتفريغ

- transcript schema.
- speaker labels.
- audio layers.
- mixer data model.
- captions editor data.

### المرحلة 3 — العربية والترجمة والدبلجة

- typography engine.
- خطوط مرخصة.
- RTL tests.
- translation review.
- voice tracks وducking.

### المرحلة 4 — الرؤية وخطة المخرج

- evidence graph.
- scene analysis.
- director plan v3.
- profiles as JSON.
- explainable decisions.

### المرحلة 5 — المحرر والتأثيرات

- timeline/story strips.
- trim and reorder.
- text overlays.
- effects.
- logo/brand kit.
- draft render.

### المرحلة 6 — Cover Studio وSEO

- cover templates.
- Arabic/English title variants.
- evidence guard.
- PNG/JPG export.

### المرحلة 7 — الإنتاج والتحديث

- final render.
- quality gates.
- update manifest.
- repair screen.
- rollback.
- signed Windows build.

كل مرحلة يجب أن تنتهي بـ:

- كود.
- اختبارات.
- تحديث docs.
- سجل مخاطر.
- demo أو fixture.
- عدم كسر المراحل السابقة.

---

## 21. ترتيب الأولويات عند نقص الوقت

إذا اضطررت للاختيار، اتبع هذا الترتيب:

1. استقرار التثبيت والإصلاح.
2. حفظ المصدر وعدم فقد بيانات المستخدم.
3. صحة التوقيت والترجمة العربية.
4. جودة الصوت وفصل الطبقات بصدق.
5. جودة خطة المخرج وعدم اختلاق الادعاءات.
6. جودة الرندر والمنصات.
7. تجربة المستخدم.
8. الغلاف والمؤثرات المتقدمة.
9. التحسينات الجمالية غير الضرورية.

لا تضف مؤثرات أو ذكاءً جديدًا قبل تثبيت الأساس.

---

## 22. تعريف الانتهاء

لا يُعتبر JAMRIG جاهزًا للإصدار إلا إذا تحققت كل النقاط التالية:

- التثبيت النظيف يعمل على Windows 10 و11.
- فشل Whisper قابل للإصلاح من داخل التطبيق.
- لا يعتمد التطبيق على `stderr` عند تشغيل GUI.
- Ollama والنماذج يمكن فحصها وإصلاحها منفردة.
- التطبيق يستأنف بعد الانقطاع.
- Full Original مطابق للمصدر hash-wise.
- الترجمة العربية تظهر صحيحة في فيديو حقيقي.
- captions والتوقيتات صحيحة بعد إزالة الصمت.
- الصوت الأصلي وصوت اللعبة والدبلجة قابلة للتحكم.
- كل قرار AI قابل للمراجعة ومصحوب بالدليل.
- العناوين والكلمات لا تحتوي ادعاءات غير مدعومة.
- يوجد draft قبل final.
- quality gate يمنع الملفات الفاسدة.
- updater يملك rollback.
- uninstall لا يمسح مشاريع المستخدم.
- كل اختبار Windows حرج موثق.

---

## 23. أمر التنفيذ الجاهز لـ AI

انسخ النص التالي إلى AI المنفّذ بعد وضعه في مجلد المستودع:

> اقرأ `docs/JAMRIG_MASTER_EXECUTION_BLUEPRINT_AR.md` كاملًا، ثم اقرأ المستودع الحالي والـREADME و`IMPLEMENTATION_STATUS.md` قبل تعديل أي ملف. نفّذ المشروع على مراحل، وابدأ بتثبيت خطأ Whisper والتثبيت والإصلاح. لا تكتفِ بتعديل ملف Python إذا كان التطبيق يعمل من EXE؛ حدّث مصدر البناء وأعد بناء نسخة Windows واختبرها. لا تحذف بيانات المستخدم أو النماذج السليمة. أضف اختبارات قبل كل تغيير جوهري. اجعل كل AI output قابلًا للتحقق عبر schema والدليل والزمن والثقة. حافظ على Full Original كما هو. أعطِ أولوية للعربية وRTL والتوقيت والصوت. عند وجود ميزة غير قابلة للتنفيذ بدقة، صمّم fallback صادقًا وأظهر تحذيرًا بدل الادعاء. بعد كل مرحلة شغّل الاختبارات، حدّث الوثائق، واذكر الملفات التي تغيرت والمشكلات المتبقية. لا تعتبر المشروع جاهزًا قبل اجتياز معايير Windows وRepair وUpdate وRollback المذكورة هنا.

---

## 24. سجل المخاطر المطلوب تحديثه

| الخطر | الأثر | الحل الإلزامي |
|---|---|---|
| نموذج كبير لا يعمل على GPU | تجمد أو نفاد ذاكرة | تشغيل متسلسل، CPU fallback، قياس الذاكرة |
| انقطاع تنزيل Whisper | فشل التثبيت | checkpoint وresume وRepair per file |
| `stderr=None` في GUI | crash في tqdm | progress sink آمن أو تعطيل progress الداخلي |
| خط عربي مكسور | مخرجات غير احترافية | shaping وfonts واختبار فيديو فعلي |
| فصل صوت غير دقيق | دبلجة/مزج سيئ | confidence وmanual review وعدم الادعاء |
| AI يختلق SEO | تضليل أو مخالفة منصة | evidence guard وreview |
| FFmpeg filter يفشل | فشل الرندر | capabilities check وfallback |
| EXE قديم | الإصلاح لا يظهر | build version وdiagnostic version |
| تحديث فاشل | فقدان تشغيل التطبيق | side-by-side install وrollback |
| حذف بيانات المستخدم | فقدان مشروع | فصل app data عن project data وbackup |
| مسار Windows غريب | فشل الملفات | pathlib واختبارات Unicode والمسافات |
| ملف مصدر بلا audio | pipeline crash | مسار فيديو بلا صوت مع تحذير مناسب |

---

## الخلاصة التنفيذية

JAMRIG ليس مجرد مقطع فيديو آلي؛ هو نظام إنتاج محلي كامل. النجاح يعتمد أولًا على الثبات، والاستئناف، والإصلاح، وصحة العربية والصوت، ثم على الذكاء الإبداعي. يجب بناء المنتج بحيث يستطيع المستخدم فهم ما فعله AI، تعديله، التراجع عنه، وإعادة إصلاح جزء واحد دون حذف كل شيء وإعادة التنزيل.

أي تنفيذ يخالف هذه المبادئ أو يقدّم واجهة جميلة فوق مثبت هش لا يُعتبر تنفيذًا ناجحًا.

---

## ملحق إلزامي — زرا التحديث والصيانة داخل التطبيق

يجب على AI المنفّذ إضافة زرين ظاهرين للمستخدم داخل شاشة `Maintenance Center` أو الإعدادات. لا يجوز اعتبار ذكر updater أو repair في الكود أو الوثيقة بديلًا عن الزرين في الواجهة.

### الزر الأول: `تحديث التطبيق`

المعرّف البرمجي:

```text
update_application_button
```

السلوك الإلزامي:

1. يفحص manifest رسميًا عبر HTTPS.
2. يعرض الإصدار الحالي والإصدار الجديد وحجم التنزيل وملخص التغييرات.
3. يوضح أن التحديث سيغير ملفات التطبيق فقط.
4. لا يلمس المشاريع أو الفيديوهات أو النماذج السليمة.
5. ينزل الحزمة إلى مجلد مؤقت.
6. يتحقق من SHA-256 والتوقيع إن وجد.
7. ينشئ backup لملفات التطبيق الحالية.
8. يغلق التطبيق بأمان.
9. يشغل `jamrig-updater.exe` مستقلًا عن التطبيق.
10. يستبدل الملفات المتغيرة فقط.
11. يشغل smoke test بعد التحديث.
12. يعمل rollback تلقائيًا إذا فشل التشغيل أو الاختبار.

إذا لم توجد نسخة أحدث، يظهر للمستخدم: `التطبيق محدث بالفعل`.

### الزر الثاني: `الصيانة والإصلاح`

المعرّف البرمجي:

```text
maintenance_repair_button
```

يفتح شاشة تحتوي على فحص وإصلاح منفصل لكل مكون:

```text
فحص شامل
إصلاح Whisper فقط
إصلاح Ollama فقط
إصلاح DeepSeek فقط
إصلاح Qwen Vision فقط
إصلاح Qwen Translation فقط
إصلاح FFmpeg وFFprobe فقط
فحص الخطوط العربية
فتح سجل الأخطاء
نسخ تقرير التشخيص
```

قواعد الصيانة:

- لا تحذف كل النماذج عند إصلاح نموذج واحد.
- لا تعيد تنزيل ملف مكتمل ومطابق للـhash.
- لا تحذف مشاريع المستخدم أو الفيديوهات أو التصديرات.
- تحفظ الملفات المؤقتة ثم تستبدلها ذريًا بعد التحقق.
- تعرض سبب الفشل والحل المقترح بالعربية والإنجليزية.
- تسجل `component`, `old_hash`, `new_hash`, `action`, `result`, و`rollback_path`.
- كل إصلاح قابل لإعادة المحاولة والاستئناف.

### عناصر واجهة مطلوبة

```python
update_btn = QPushButton("تحديث التطبيق")
repair_btn = QPushButton("الصيانة والإصلاح")
diagnose_btn = QPushButton("فحص صحة التطبيق")
```

يجب أن تظهر الأزرار في الواجهة العربية والإنجليزية، وأن تكون قابلة للاستخدام بدون PowerShell. PowerShell يمكن أن يكون أداة داخلية موقعة للبناء أو الإصلاح، لكنه ليس واجهة المستخدم الأساسية.

### الملفات المطلوبة لتنفيذ الزرين

```text
engine/updater.py
engine/repair.py
engine/diagnostics.py
app/widgets/maintenance_center.py
installer/updater/updater.py
installer/updater/build_updater.ps1
installer/update-manifest.example.json
schemas/update-manifest.schema.json
tests/test_updater.py
tests/test_repair.py
tests/test_maintenance_ui.py
```

### شرط القبول

لا تقبل المهمة على أنها مكتملة إلا إذا ظهر الزران فعليًا في GUI، وعمل كل منهما في اختبار Windows:

```text
زر تحديث التطبيق -> يحدّث نسخة قديمة مع الحفاظ على project data.
زر الصيانة والإصلاح -> يصلح Whisper أو نموذجًا واحدًا دون حذف أو إعادة تنزيل المكونات السليمة.
```

---

# ملحق نهائي ملزم — إصدار كامل من أول مرة

## أ. قرار المنتج

هذه الوثيقة هي المرجع النهائي الوحيد لتنفيذ JAMRIG. لا يُسمح للمنفذ بتقسيم المنتج إلى نسخة ناقصة ثم تسليمها للمستخدم بحجة إضافة الإصلاحات لاحقًا. يجب تنفيذ ميزات المنتج الأساسية ونظام التثبيت والإصلاح والتحديث والاختبارات قبل إنشاء أول نسخة قابلة للتوزيع.

المقصود بـ"مرة واحدة" ليس ادعاء استحالة ظهور أي خطأ في أي جهاز؛ فهذا غير واقعي في البرمجيات. المقصود هو أن تصميم المنتج يمنع الأخطاء المعروفة مسبقًا، ويحتوي على علاج داخلي لكل مكوّن، ولا يجعل المستخدم يعود للمستودع أو PowerShell أو حذف التطبيق لإصلاح مشكلة عادية.

## ب. ما يجب أن يكون موجودًا قبل بناء أول EXE

لا يجوز تشغيل `build_windows.ps1` لإنتاج نسخة نهائية قبل تحقق القائمة التالية:

```text
[ ] مشروع قابل للحفظ والاستئناف.
[ ] Full Original محفوظ دون تعديل.
[ ] Evidence Graph وخطة المخرج والتحقق من الأدلة.
[ ] مجلس الأدوار وساحة القرارات.
[ ] التفريغ مع اللغة والثقة والتوقيت.
[ ] الترجمة والمراجعة والدبلجة.
[ ] العربية RTL والخطوط المختبرة بفيديو فعلي.
[ ] طبقات صوت المتحدث/اللعبة/الموسيقى/المؤثرات.
[ ] التايملاين والمؤثرات والشعار والهوية.
[ ] Cover Studio.
[ ] SEO evidence guard.
[ ] Draft render وFinal render.
[ ] Quality Gate بصري وسمعي وبياني.
[ ] زر تحديث التطبيق داخل GUI.
[ ] زر الصيانة والإصلاح داخل GUI.
[ ] إصلاح Whisper فقط دون حذف بقية النماذج.
[ ] إصلاح كل نموذج بشكل منفصل.
[ ] إصلاح FFmpeg/FFprobe بشكل منفصل.
[ ] Checkpoints واستئناف بعد الانقطاع.
[ ] Update manifest وSHA-256 والتوقيع إن أمكن.
[ ] Updater مستقل وRollback.
[ ] Diagnostic report قابل للنسخ.
[ ] اختبار clean install على Windows 10 و11.
[ ] اختبار upgrade من نسخة أقدم.
[ ] اختبار فشل الإنترنت والمساحة والصلاحيات.
[ ] اختبار تشغيل GUI بدون stderr.
```

إذا كانت أي خانة غير مكتملة، فالنسخة اسمها `development build` ولا تُقدّم للمستخدم كنسخة جاهزة.

## ج. الإصلاح النهائي لمشكلة Whisper

لا تعتمد النسخة النهائية على progress bar داخلي قد يكتب إلى `None`. يجب تنفيذ واحد من الحلين التاليين، والأفضل تنفيذ الاثنين:

1. downloader آمن يكتب إلى stream مضمون أو لا يستخدم stream مطلقًا.
2. تعطيل progress الداخلي للمكتبة واستخدام callback داخلي خاص بـ JAMRIG يرسل التقدم إلى GUI.

يجب أن يسجل الخطأ كاملًا:

```json
{
  "component": "whisper",
  "stage": "download",
  "exception_type": "...",
  "message": "...",
  "traceback": "...",
  "retryable": true,
  "partial_files": [],
  "attempt": 1,
  "repair_action": "repair_whisper_only"
}
```

لا يكفي تعديل `engine/first_run.py` إذا كان المستخدم يشغل EXE. يجب أن تكون دورة الإصلاح:

```text
source change
-> unit test with stderr=None
-> PyInstaller build
-> installer build
-> clean Windows install
-> first-run test
-> interrupted download test
-> retry/repair test
-> release
```

## د. تجربة التثبيت النهائية

المثبت يجب أن يكون ثنائي اللغة ويعرض:

- فحص Windows والمعمارية.
- فحص المساحة على كل قرص مستخدم.
- فحص صلاحيات الكتابة.
- فحص FFmpeg وFFprobe.
- فحص Ollama وتشغيله أو إصلاحه.
- فحص النماذج واحدًا واحدًا.
- فحص Whisper ملفًا ملفًا.
- فحص الخطوط العربية.
- فحص GPU ثم اختيار CUDA أو CPU.
- زر إلغاء آمن.
- زر إعادة المحاولة.
- زر فتح التشخيص.
- زر إصلاح المكوّن الحالي فقط.

بعد اكتمال التثبيت يجب تشغيل smoke test محلي قبل فتح الاستوديو:

```text
import app
load PySide6
locate FFmpeg
connect Ollama if enabled
verify component manifest
load Whisper if installed
open main window
```

إذا فشل smoke test، لا يعلن المثبت نجاحًا، بل يفتح شاشة الصيانة ويحدد المكون.

## هـ. شاشة الصيانة الإلزامية

يجب أن تكون شاشة مستقلة يمكن فتحها من:

```text
الشاشة الرئيسية > الإعدادات > الصيانة والإصلاح
```

وتحتوي على بطاقات حالة:

```text
Application Runtime     Healthy / Repairable / Failed
FFmpeg                  Healthy / Repairable / Missing
Ollama Service           Healthy / Repairable / Missing
DeepSeek                 Healthy / Repairable / Missing
Qwen Vision              Healthy / Repairable / Missing
Qwen Translation        Healthy / Repairable / Missing
Whisper                  Healthy / Repairable / Missing
Arabic Fonts             Healthy / Repairable / Missing
Disk Space               Healthy / Low / Critical
```

كل بطاقة بها:

```text
فحص
إصلاح هذا المكون
فتح السجل
نسخ التفاصيل
```

لا يوجد زر عام اسمه "احذف كل شيء وأعد التثبيت" في المسار الطبيعي. هذا الإجراء لا يظهر إلا كخيار أخير واضح، وبعد backup، وبموافقة المستخدم.

## و. التحديث الإلزامي داخل أول نسخة

يجب أن يكون زر `تحديث التطبيق` موجودًا منذ أول إصدار، حتى لو لم توجد نسخة أحدث وقت البناء.

عند عدم وجود تحديث، يجب أن يعمل الزر ويعرض:

```text
أنت تستخدم أحدث إصدار.
آخر فحص: التاريخ والوقت.
المكونات السليمة: ...
```

عند وجود تحديث:

```text
check manifest
show release notes
ask confirmation
download temp package
verify signature/hash
backup application files
close app
run updater
replace only changed files
run smoke test
rollback on failure
write update report
```

يجب ألا يؤدي تحديث التطبيق إلى حذف أو إعادة تنزيل النماذج إلا إذا نصت ملاحظات الإصدار على تغيير موديل معين، وحتى حينها يعالج الموديل كعنصر مستقل.

## ز. قواعد عدم الفشل الكلي

كل ميزة اختيارية لها fallback:

| الميزة | الفشل | البديل |
|---|---|---|
| Vision model | غير مثبت أو نفاد ذاكرة | scene heuristics + تحذير |
| DeepSeek planner | غير متاح | heuristic plan + مراجعة بشرية |
| Translation model | غير متاح | source captions فقط |
| Dubbing voice | غير مثبت | captions دون دبلجة |
| Audio separation | ثقة منخفضة | original mix + manual mixer |
| Arabic font | غير موجود | bundled fallback + تحذير |
| GPU | فشل CUDA | CPU fallback |
| Internet | منقطع | resume/offline safe mode |
| Effect | filter unsupported | safe no-op effect |
| Cover AI | فشل | template editor يدوي |

أي فشل اختياري لا يحول المشروع إلى حالة مجهولة أو يغلق التطبيق.

## ح. Gate نهائي قبل إعلان الإصدار

يجب أن ينتج build pipeline ملفًا مثل:

```json
{
  "version": "...",
  "commit": "...",
  "python": "...",
  "os_target": "windows-x64",
  "tests_passed": true,
  "clean_install_passed": true,
  "repair_passed": true,
  "update_passed": true,
  "rollback_passed": true,
  "arabic_render_passed": true,
  "whisper_resume_passed": true,
  "original_preservation_passed": true,
  "artifact_sha256": "..."
}
```

لا يُنشر installer إذا كانت أي قيمة حرجة `false`.

## ط. تعليمات مباشرة للـAI المنفّذ

نفّذ هذه الوثيقة كعقد تسليم كامل. لا تختصر نظام الزرين إلى دوال داخلية، ولا تعتبر كتابة README تنفيذًا. يجب أن تظهر الواجهات وتعمل على Windows فعلًا. لا تسلّم نسخة تعتمد على تدخل المستخدم في PowerShell لإصلاح الأعطال المعتادة. لا تحذف البيانات كحل أول. لا تقل إن EXE تم إصلاحه ما لم تُبنَ نسخة جديدة وتُختبر.

قبل نهاية المهمة، اعرض تقريرًا يربط كل مطلب في هذه الوثيقة بملف كود واختبار ونتيجة تشغيل. أي مطلب لا يملك ملفًا واختبارًا ونتيجة يجب اعتباره غير مكتمل.

## ي. تعريف التسليم النهائي

التسليم المقبول هو:

```text
مستودع منظم
+ كود كامل
+ اختبار كامل
+ Windows installer جديد
+ updater مستقل
+ Repair Center داخل GUI
+ زر تحديث داخل GUI
+ زر صيانة داخل GUI
+ تقارير تشخيص
+ manifest وhash
+ rollback
+ دليل تشغيل عربي/إنجليزي
+ سجل قبول Windows
```

هذه هي النسخة الوحيدة التي ينبغي تسليمها للمستخدم النهائي. لا تُرسل له تعليمات بحث عن ملف Python داخل EXE، ولا تطلب منه حذف مجلدات النماذج، ولا تجعل إصلاح الخطأ المعتاد يعتمد على المطور.
