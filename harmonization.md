# MIMIC-IV <-> eICU Harmonization Crosswalk

## 1. Overview

This document provides a systematic crosswalk between MIMIC-IV and eICU databases for multi-database research. It maps equivalent concepts across the two databases, highlighting differences in table structures, field names, data granularity, and units.

### Key Differences Summary
| Feature | MIMIC-IV | eICU |
|---------|----------|------|
| **Hospital system** | Beth Israel Deaconess Medical Center (BIDMC) | ~200 hospitals (various) |
| **Time period** | 2008-2022 | 2014-2015 |
| **Database structure** | Relational (normalized) | Relational (semi-normalized) |
| **Primary key** | subject_id, hadm_id, stay_id | patientunitstayid |
| **Time reference** | Absolute timestamps (charttime) | Relative offsets from admission (offset in minutes) |
| **ICD codes** | ICD-9 + ICD-10 (post-Oct 2015) | Predominantly ICD-9 |
| **Lab identification** | itemid (numeric) | labname (text string) |
| **Severity scores** | Calculable (SOFA, OASIS, APACHE II) | Pre-calculated (APACHE IV) |
| **Pre-admission data** | Available (limited) | Not available |
| **Long-term mortality** | Available (via Social Security) | Not available (in-hospital only) |

## 2. Core Table Mapping

| Concept | MIMIC-IV Table | eICU Table | Notes |
|---------|---------------|------------|-------|
| **Patients** | `patients` | `patient` | MIMIC: subject_id; eICU: patientunitstayid |
| **Admissions** | `admissions` | `patient` (same table) | eICU merges patient + admission into one table |
| **ICU stays** | `icustays` | `patient` (unitstayid fields) | MIMIC has separate icustays; eICU uses patient table |
| **Lab results** | `labevents` | `lab` | MIMIC: itemid; eICU: labname |
| **Vital signs** | `chartevents` | `vitalperiodic`, `vitalaperiodic` | eICU splits into periodic and aperiodic |
| **Medications** | `prescriptions` (orders), `inputevents_mv` (administration) | `medication` (orders), `infusiondrug` (infusions) | Key difference: eICU separates oral/IV meds from infusions |
| **Procedures** | `procedureevents_mv` | `procedure`, `treatment` | eICU separates procedures from treatments |
| **Output** | `outputevents` | `output`, `intakeoutput` | Similar structure |
| **Microbiology** | `microbiologyevents` | `microculture`, `microbiology` | eICU splits cultures from microbiology |
| **Diagnoses** | `diagnoses_icd` | `diagnosis` | MIMIC: structured ICD codes; eICU: ICD codes + free text |
| **Cost/charges** | Not available | Not available | Neither database has cost data |

## 3. Demographic Field Mapping

| Concept | MIMIC-IV Field | MIMIC-IV Table | eICU Field | eICU Table | Conversion |
|---------|---------------|----------------|-----------|------------|-----------|
| Patient ID | `subject_id` | patients | `patientunitstayid` | patient | N/A (different granularity) |
| Hospital ID | `hadm_id` | admissions | `patientunitstayid` | patient | N/A (implicit in eICU) |
| ICU stay ID | `stay_id` | icustays | `patientunitstayid` | patient | eICU uses same ID for both |
| Age | `anchor_age` | patients | `age` | patient | Handle ">89" text in eICU |
| Sex | `gender` | patients | `gender` | patient | Direct mapping |
| Race | `race` | admissions | `ethnicity` | patient | Standardize categories |
| Weight | itemid 226512 | chartevents | `admissionweight` | patient | MIMIC: kg; eICU: lbs (x 0.4536) |
| Height | itemid 226707/226745 | chartevents | `admissionheight` | patient | MIMIC: cm; eICU: inches (x 2.54) |
| Admission time | `admittime` | admissions | `hospitaladmittime` | patient | Absolute vs relative |
| ICU admission time | `intime` | icustays | `unitenteroffset` | patient | Absolute vs relative offset (min) |
| ICU discharge time | `outtime` | icustays | `unitdischargeoffset` | patient | Absolute vs relative offset (min) |
| Hospital discharge time | `dischtime` | admissions | `hospitaldischargetimeoffset` | patient | Absolute vs relative offset (min) |
| Discharge status | `hospital_expire_flag` | admissions | `hospitaldischargestatus` | patient | MIMIC: 0/1; eICU: 0/1 |
| Admission type | `admission_type` | admissions | `admissiontype` | patient | Similar categories |
| ICU type | `first_careunit` | icustays | `unittype` | patient | Standardize MICU/SICU etc. |
| Insurance | `insurance` | admissions | Not available | -- | eICU limitation |
| Death time | `deathtime` | admissions | Inferred from status | patient | eICU: no exact timestamp |
| DOD (long-term) | `dod` | patients | Not available | -- | eICU: no long-term mortality |

## 4. Lab Value Mapping

| Lab | MIMIC-IV itemid | MIMIC-IV Table | eICU labname pattern | eICU Table | Note |
|-----|----------------|----------------|---------------------|-----------|------|
| Creatinine | 50912 | labevents | creatinine (exclude BUN, eGFR) | lab | Both mg/dL |
| BUN | 51006 | labevents | BUN, urea nitrogen | lab | MIMIC: mg/dL; eICU: may vary |
| Sodium | 50983 | labevents | sodium | lab | Both mEq/L |
| Potassium | 50971 | labevents | potassium, K | lab | Both mEq/L |
| Glucose | 50931 | labevents | glucose, BG | lab | Both mg/dL |
| Hemoglobin | 51222 | labevents | hemoglobin, Hgb | lab | Both g/dL |
| WBC | 51301 | labevents | WBC, white blood cell | lab | Both 10^9/L |
| Platelets | 51265 | labevents | platelet count | lab | Both 10^9/L |
| Lactate | 50813 | labevents | lactate | lab | Both mmol/L |
| Bilirubin (total) | 50885 | labevents | bilirubin (total) | lab | MIMIC: mg/dL; eICU: verify unit |
| ALT | 50861 | labevents | ALT, SGPT | lab | Both IU/L |
| AST | 50878 | labevents | AST, SGOT | lab | Both IU/L |
| Albumin | 50821 | labevents | albumin | lab | Both g/dL |
| INR | 51237 | labevents | INR | lab | Both ratio |
| pH | 50820 | labevents | pH | lab (ABG) | Both unitless |
| PaO2 | 50821 | labevents | paO2, PO2 (arterial) | lab | Both mmHg |
| PaCO2 | 50818 | labevents | paCO2, PCO2 (arterial) | lab | Both mmHg |
| Bicarbonate | 50882 | labevents | bicarbonate, HCO3 | lab | Both mEq/L |
| Troponin T | 51003 | labevents | troponin T | lab | ng/mL; assay may differ |
| Procalcitonin | 53140 (approx) | labevents | procalcitonin, PCT | lab | ng/mL |

## 5. Vital Signs Mapping

| Concept | MIMIC-IV itemid | MIMIC-IV Table | eICU Field | eICU Table | Note |
|---------|----------------|----------------|-----------|-----------|------|
| Heart rate | 220045 | chartevents | nursingchartvalue (HR) | vitalperiodic | Both bpm |
| MAP | 220052, 220050 | chartevents | nursingchartvalue (MAP) | vitalperiodic | Both mmHg |
| SBP | 220179 | chartevents | nursingchartvalue (SBP) | vitalperiodic | Both mmHg |
| DBP | 220180 | chartevents | nursingchartvalue (DBP) | vitalperiodic | Both mmHg |
| Respiratory rate | 220210 | chartevents | nursingchartvalue (RR) | vitalperiodic | Both breaths/min |
| SpO2 | 220277 | chartevents | nursingchartvalue (SpO2) | vitalperiodic | Both % |
| Temperature | 223761, 223762 | chartevents | nursingchartvalue (Temp) | vitalperiodic | MIMIC: C; eICU: verify unit |
| GCS total | 198 | chartevents | observationcelldescription (GCS) | observation | Both 3-15 |

## 6. Medication Mapping

| Concept | MIMIC-IV | eICU | Note |
|---------|----------|------|------|
| Medication orders | `prescriptions` | `medication` | Different field structures |
| IV infusions | `inputevents_mv` | `infusiondrug` | eICU has rate and volume; MIMIC has rate and amount |
| Drug identification | itemid (numeric) | drugname (text) | Both need synonym handling |
| Drug start | `startdate` | `drugstartoffset` | Absolute vs relative |
| Drug end | `enddate` | `drugstopoffset` | Absolute vs relative |
| Drug rate | `rate` | `infusionrate` | MIMIC: units vary; eICU: units vary by center |
| Drug amount | `amount` | `volumeentered` | May need estimation from rate x duration |

### Vasopressor Crosswalk
| Drug | MIMIC-IV itemid | eICU drugname pattern |
|------|----------------|---------------------|
| Norepinephrine | 221906 | norepinephrine, levophed, norepinephrine bitartrate |
| Vasopressin | 222315 | vasopressin, pitressin |
| Epinephrine | 221652 | epinephrine, adrenaline |
| Dopamine | 221662 | dopamine, intropin |
| Dobutamine | 221753 | dobutamine, dobutrex |
| Phenylephrine | 221749 | phenylephrine, neosynephrine |
| Milrinone | 221986 | milrinone, primacor |

### Antibiotic Crosswalk (Common IV)
| Drug | MIMIC-IV (prescriptions.drug) | eICU (medication.drugname) |
|------|------------------------------|--------------------------|
| Vancomycin | vancomycin | vancomycin |
| Piperacillin-Tazobactam | piperacillin-tazobactam, zosyn | piperacillin-tazobactam, zosyn |
| Meropenem | meropenem | meropenem |
| Cefepime | cefepime | cefepime |
| Ceftriaxone | ceftriaxone, rocephin | ceftriaxone, rocephin |
| Levofloxacin | levofloxacin, levaquin | levofloxacin, levaquin |

## 7. Procedure Mapping

| Procedure | MIMIC-IV itemid | eICU Source | eICU Pattern |
|-----------|----------------|-------------|-------------|
| Endotracheal intubation | 225792 | procedure | intubation, endotracheal |
| Central line insertion | 225253, 225256 | procedure | central line, CVP |
| Dialysis catheter | 225797 | procedure | dialysis catheter |
| CRRT | 225818-225821 | treatment | CRRT, hemofiltration, hemodialysis |
| Tracheostomy | 225287 | procedure | tracheostomy |
| Chest tube | 225298 | procedure | chest tube |
| Paracentesis | 225466 | procedure | paracentesis |
| Lumbar puncture | 225548 | procedure | lumbar puncture |

## 8. Output Mapping

| Output | MIMIC-IV itemid | MIMIC-IV Table | eICU Source | eICU Pattern |
|--------|----------------|----------------|-------------|-------------|
| Urine | 40055, 43175, 226559 | outputevents | output / intakeoutput | cellpathway = Urinary |
| NG tube output | 226557 | outputevents | output / intakeoutput | cellpathway = NG / Nasogastric |
| Chest tube drain | 226558 | outputevents | output / intakeoutput | cellpathway = Chest |
| Surgical drain | 226560 | outputevents | output / intakeoutput | cellpathway = Drain |

## 9. Time Reference Conversion

| MIMIC-IV | eICU | Conversion |
|----------|------|-----------|
| `charttime` (absolute datetime) | `labresulttimeoffset` (minutes from ICU admission) | eICU absolute time = patient.hospitaladmittime + offset |
| `starttime` (absolute) | `drugstartoffset` (minutes) | Same pattern |
| `endtime` (absolute) | `drugstopoffset` (minutes) | Same pattern |
| `intime` (ICU admission, absolute) | `unitenteroffset` (minutes from hospital admission) | eICU ICU time = patient.hospitaladmittime + unitenteroffset |
| `outtime` (ICU discharge, absolute) | `unitdischargeoffset` (minutes) | Same pattern |

### Converting eICU offsets to "hours from ICU admission"
```sql
-- In eICU, offsets are typically from hospital admission
-- ICU-specific offsets use unitenteroffset as baseline

-- Option A: Time from hospital admission
SELECT
    labresulttimeoffset / 60.0 AS hours_from_hospital_admission
FROM lab;

-- Option B: Time from ICU admission (requires subtraction)
SELECT
    (l.labresulttimeoffset - p.unitenteroffset) / 60.0 AS hours_from_icu_admission
FROM lab l
JOIN patient p ON l.patientunitstayid = p.patientunitstayid;
```

## 10. Microbiology Mapping

| Concept | MIMIC-IV | eICU | Note |
|---------|----------|------|------|
| Culture orders | `microbiologyevents` | `microculture` | MIMIC: one table; eICU: split |
| Organism ID | `org_name` | `organismname` | Similar structure |
| Specimen type | `specimen_type` | `culturesite` | Standardize names |
| Culture time | `chartdate` / `charttime` | `culturetakenoffset` | Absolute vs relative |
| Sensitivity | `ab_name`, `interpretation` | `antibioticname`, `sensitivitylevel` | Different field names |

## 11. Severity Score Mapping

| Score | MIMIC-IV | eICU | Cross-Database Strategy |
|-------|----------|------|------------------------|
| SOFA | Calculable (see sofa.md) | Calculable (less granular) | Use SOFA in both; accept eICU limitations |
| APACHE II | Calculable | Not pre-calculated | Calculate in both |
| APACHE IV | Calculable | **Pre-calculated** in `apacheresult` | Use eICU pre-calculated; calculate for MIMIC |
| SAPS II | Calculable | Not pre-calculated | Calculate in both |
| OASIS | Validated for MIMIC | Not validated | MIMIC-only; use SAPS/SOFA for eICU |
| qSOFA | Calculable from vitals | Calculable from vitals | Use in both |

## 12. Data Availability Comparison

| Data Element | MIMIC-IV | eICU | Strategy for Multi-DB Study |
|-------------|----------|------|---------------------------|
| Pre-admission labs | Yes (limited) | No | Restrict to ICU-only variables |
| Long-term mortality | Yes (dod from SSN) | No (in-hospital only) | Use in-hospital mortality as common endpoint |
| ICD-10 codes | Partial (post-2015) | Rare | Use ICD-9 for both |
| APACHE IV score | Calculate | Pre-calculated | Use both |
| Pre-admission diagnoses | Yes | No | Acknowledge limitation for comorbidities |
| MRI/Imaging data | No | No | Neither database has imaging |
| Nursing notes (free text) | Yes | No | MIMIC-only |
| Discharge summary | Yes | Limited | Use structured fields only |
| Center/hospital info | 1 center | ~200 centers | Adjust for center effects in eICU |

## 13. Practical Tips for Multi-Database Studies

1. **Start with eICU APACHE IV** for severity adjustment (pre-calculated, validated)
2. **Use SOFA as common denominator** for organ dysfunction across both databases
3. **Restrict mortality endpoint to in-hospital** (common to both)
4. **Standardize lab extraction** using this crosswalk; create helper functions in R/Python
5. **Report database-specific limitations** in every manuscript
6. **Meta-analyze rather than pool** when heterogeneity between databases is high
7. **Test code on both databases** before running final extraction
8. **Document all unit conversions**; create a shared constants file
