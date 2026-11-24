# 10 high-quality annotation sites — all annotation types

**Generated:** 29 October 2026  
**Source of truth:** [`data/shortlist.json`](../data/shortlist.json)  
**Tool:** `python -m annotation_radar shortlist --all-types`

This is the curated shortlist, not the full 49-platform directory. It answers a narrower question:

> Which ten legitimate sites should Ryan actually work through, and do they cover every kind of annotation?

**Yes — collectively they cover all six families.** Five of the ten cover all six individually; the other five cover at least four. The tool enforces this: `shortlist --all-types` checks the union of the selected sites and fails if any family is missing.

---

## The six annotation families

| Type | What it includes |
|---|---|
| **Video** | Frame-by-frame labeling, object tracking, action/event recognition, VLA and robotics video. |
| **Image** | Bounding boxes, polygons, segmentation, keypoints, OCR, medical imaging. |
| **Audio** | Transcription, diarization, speech collection, sound-event labeling. |
| **Text** | NER, classification, ranking, RLHF, moderation, document annotation. |
| **3D / LiDAR** | Point clouds, cuboids, 3D tracking, sensor fusion, autonomous-vehicle data. |
| **Multimodal** | Video+text, audio+text, sensor fusion, agent traces, VLA. |

---

## The shortlist

| # | Site | Quality | Kenya | Types | Pay | Link |
|---:|---|---:|---|---|---|---|
| 1 | **iMerit** | 96 | Likely | 6/6 | Varies; enterprise/contract | [imerit.ai/careers](https://imerit.ai/careers) |
| 2 | **Sama** | 94 | Eligible | 6/6 | Local market salary | [sama.com/careers](https://www.sama.com/careers) |
| 3 | **TELUS Digital AI Community** | 93 | Likely | 6/6 | Often $8–$20/hr | [AI Community](https://www.telusinternational.com/careers/ai-community) |
| 4 | **CloudFactory** | 91 | Eligible | 5/6 | Local monthly salary | [cloudfactory.com/careers](https://www.cloudfactory.com/careers) |
| 5 | **SME Careers (SuperAnnotate)** | 90 | Eligible | 6/6 | Up to $150/hr | [sme.careers](https://sme.careers) |
| 6 | **micro1** | 89 | Eligible | 6/6 | Entry ~$6–$10/hr; expert higher | [micro1.ai/jobs](https://www.micro1.ai/jobs) |
| 7 | **Digital Divide Data (DDD)** | 88 | Eligible | 5/6 | Local salary; boot-camp stipend | [digitaldividedata.com/careers](https://www.digitaldividedata.com/careers) |
| 8 | **Shaip** | 87 | Eligible | 4/6 | Varies by project | [shaip.com](https://www.shaip.com) |
| 9 | **YPAI** | 86 | Eligible | 4/6 | KES 800–1,200/hr | [YPAI jobs](https://freelancer.ypai.ai/jobs/) |
| 10 | **BLEND Localization** | 84 | Eligible | 4/6 | Not published | [talents.getblend.com](https://talents.getblend.com) |

Quality is an **editorial score (0–100)**, not a guarantee. It weighs legitimacy, payment clarity, breadth of annotation types, Kenya access, and active work.

---

## Coverage matrix

| Type | Sites covering it | Count |
|---|---|---:|
| **Video** | iMerit, Sama, TELUS, CloudFactory, SME Careers, micro1, DDD, Shaip, YPAI, BLEND | **10/10** |
| **Image** | iMerit, Sama, TELUS, CloudFactory, SME Careers, micro1, DDD, Shaip, YPAI, BLEND | **10/10** |
| **Audio** | iMerit, Sama, TELUS, SME Careers, micro1, Shaip, YPAI, BLEND | **8/10** |
| **Text** | iMerit, Sama, TELUS, CloudFactory, SME Careers, micro1, DDD, Shaip, YPAI, BLEND | **10/10** |
| **3D / LiDAR** | iMerit, Sama, TELUS, CloudFactory, SME Careers, micro1, DDD | **7/10** |
| **Multimodal** | iMerit, Sama, TELUS, CloudFactory, SME Careers, micro1, DDD | **7/10** |

### Sites that cover all six

**iMerit, Sama, TELUS Digital AI Community, SME Careers (SuperAnnotate), micro1.**

### Sites with a deliberate gap

- **CloudFactory, DDD:** 5/6 — audio is project-dependent rather than a core advertised track.
- **Shaip, YPAI, BLEND:** 4/6 — no 3D/LiDAR-first track advertised. Shaip does 2D/3D boxes but not LiDAR-first work; YPAI and BLEND focus on video/image/audio/text.

That is why the shortlist is a **portfolio**, not a single-platform bet. No single site is the best at every modality and every pay level.

---

## Why these ten

### 1. iMerit — the broadest verified coverage
Enterprise annotation across image, video, audio, text, LiDAR/3D, DICOM, PDF, and multimodal sensor work. It also has a live worldwide video-annotation contractor role. **Watch-out:** enterprise delivery is mostly India-based; global contractor roles are the Kenya path.

### 2. Sama — the Nairobi anchor
A Nairobi-based B Corp with production-grade image, video, 3D/LiDAR, audio, text, and multimodal work. **Watch-out:** most roles are location-based in Kenya/Uganda, not global remote.

### 3. TELUS Digital AI Community — the global all-types community
Verified coverage across video, image, audio, text, 3D sensor fusion, and geo data, with active Kenya listings. **Watch-out:** assessments and project matching; pay varies.

### 4. CloudFactory — Kenya delivery at scale
Kenya operations and managed image, video, text, LiDAR/3D, and sensor-fusion workflows. **Watch-out:** employment-like and location-dependent.

### 5. SME Careers (SuperAnnotate) — the expert path
SuperAnnotate’s editor covers image, video, audio, text, LiDAR, and multimodal work; SME Careers is the expert network with a high hourly ceiling. **Watch-out:** matching can take weeks.

### 6. micro1 — the high-volume marketplace
Video, image, audio, text, 2D/3D, and robotics-multimodal projects; high volume of Kenya-eligible roles. **Watch-out:** entry rates are low and project matching is required.

### 7. DDD — the AV/ADAS specialist
Nairobi delivery center with AV/ADAS boot camps covering LiDAR, 3D boxes, image/video, sensor fusion, and transcription. **Watch-out:** AV/ADAS roles often need 1+ years experience and an in-person boot camp.

### 8. Shaip — the language/audio specialist
Image, video, audio/speech, and text across 65+ languages, with strong African-language coverage. **Watch-out:** project-based vendor work; not a self-serve job board.

### 9. YPAI — the transparent Kenya freelance option
Kenya-only freelance pool with published hourly pay, image/video/audio/text projects, biweekly PayPal/Wise/bank payment, and no fees. **Watch-out:** project work has gaps; no 3D/LiDAR track.

### 10. BLEND Localization — the live recruiter lead
A live video-data-annotation post with Kenyans explicitly confirmed eligible, plus video/audio/text/photo-tagging work. **Watch-out:** pay not published; confirm rate and terms before a long assessment.

---

## Use the tool

```powershell
cd annotation-radar

# The full 10-site shortlist, with coverage check
python -m annotation_radar shortlist --all-types

# Only sites that cover 3D/LiDAR
python -m annotation_radar shortlist --type 3d

# Only sites that cover both video and audio
python -m annotation_radar shortlist --type video --type audio

# Machine-readable output for a script
python -m annotation_radar shortlist --json
```

The command fails if the selected sites do not cover every family when `--all-types` is used. That is the guard against a shortlist that quietly drops a modality.

---

## Adding or changing a site

Edit [`data/shortlist.json`](../data/shortlist.json). Each site needs:

- `rank`, `name`, `url`, `type`, `kenya`, `pay`, `quality` (0–100)
- `annotation_types` (at least four of `video`, `image`, `audio`, `text`, `3d`, `multimodal`)
- `why`, `coverage_note`, `kenya_note`, `evidence`, `caveat`

Then:

```powershell
python -m annotation_radar reclassify   # re-exports docs/data/shortlist.json
```

The test suite checks that the file has 10 sites, every site covers at least four types, all six types are covered, and the quality/coverage claims are internally consistent.

```powershell
python -m unittest discover -s tests -v
```

---

## Caveats

- **Coverage is company-level, not project-level.** A site may support audio but have no audio project open in Kenya today. Check current listings.
- **Quality scores are editorial.** They are a prioritisation aid, not an audit or a payment guarantee.
- **Kenya eligibility varies by project.** “Eligible” means the company has hired in Kenya or accepts Kenyan applicants; the specific project still needs confirmation.
- **No pay-to-apply.** None of these ten should ask you to pay a registration or equipment fee.

---

## Evidence

- [iMerit — data annotation services](https://imerit.ai/solutions/computer-vision/data-annotation-services/)
- [Sama — primary services](https://www.sama.com/primary-services)
- [TELUS Digital — data annotation](https://www.telusdigital.com/solutions/data-for-ai-training/data-annotation-services)
- [CloudFactory — use cases](https://www.cloudfactory.com/use-cases)
- [SuperAnnotate — annotation tool](https://www.superannotate.com/annotation-tool)
- [micro1 — robotics data](https://www.micro1.ai/robotics)
- [DDD — AV/ADAS role](https://ke.linkedin.com/jobs/view/data-labelers-av-adas-at-digital-divide-data-ddd-4473288537)
- [Shaip — training data](https://www.shaip.com/training-data/)
- [YPAI — data annotator, Kenya](https://freelancer.ypai.ai/jobs/openings/data-annotator-ke)
- [BLEND — recruiter post](https://x.com/Klymen10ko/status/2115150632659390702)
