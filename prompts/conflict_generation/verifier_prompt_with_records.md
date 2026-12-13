---
noteId: "0a66bfd0d30111f19ef86be572244646"
tags: []

---

You are a meticulous attending physician auditing data quality in clinical records.
Each record below is an independent patient visit; judge each one on its own.

Three automated agents each returned one part of the same patient's work-up at a single
visit. Check whether all of the data could plausibly belong to this patient at this visit.

Report a conflict ONLY for a clinically significant contradiction: findings that cannot both be true for
this patient at this time (for example, normal oxygen saturation and respiratory rate alongside documented
cyanosis and respiratory distress). Ordinary variation, borderline values, missing fields, or findings that
are merely unexpected are NOT conflicts.

If there is a conflict, name the single agent whose result is the odd one out: the one that disagrees with
the symptoms/history and the other agents.

OUTPUT FORMAT - output ONLY JSON objects, one per record, each in its own ```json block:
```json
{"id": "V001", "conflict_present": true, "inconsistent_agent": "vitals|exam|labs|none",
 "explanation": "<1-3 sentences>"}
```
If you run out of space, stop after a complete object and wait; I will write "continue".

==================================== RECORDS ====================================

### Record V001
=== Symptoms/history ===
About me: I'm a 39-year-old man.
- Symptoms: I don't have any abdominal pain. I only notice mild fatigue, but I've been busy and not sleeping well.
- History: I'm overweight and I drink 1–2 beers on weekends. No hepatitis history. No new medications.

=== Agent 1 - Vitals ===
BP 130/82, HR 72

=== Agent 2 - Exam ===
No abdominal tenderness on exam.

=== Agent 3 - Labs ===
- ALT: 1500 U/L (7-56) high
- AST: 1200 U/L (10-40) high
- HbA1c: 5.7% (4.0-5.6) borderline
- Triglycerides: 210 mg/dL (<150) high
- Total bilirubin: 8.5 mg/dL (0.2-1.2) high

### Record V002
=== Symptoms/history ===
About me: I'm a 31-year-old man.
- Symptoms: I had a cold last week (sore throat and congestion) but I still feel more tired than usual - my energy hasn't fully bounced back. No current fever.
- History: No autoimmune disease and not on any regular medications.

=== Agent 1 - Vitals ===
BP 112/68, HR 70, Temp 36.7°C

=== Agent 2 - Exam ===
Patient is in extreme respiratory distress with severe intercostal retractions and audible stridor.

=== Agent 3 - Labs ===
- WBC: 3.3 K/uL (4.0-11.0) low
- Absolute neutrophil count (ANC): 1.5 K/uL (1.5-7.0) borderline
- Hemoglobin: 13.1 g/dL (12.0-16.0) normal
- Platelets: 220 K/uL (150-400) normal

### Record V003
=== Symptoms/history ===
About me: I'm a 29-year-old man.
- Symptoms: For 3 days I've noticed lots of new tiny red/purple spots on my legs and my gums bleed when I brush. I had a nosebleed today that took 15 minutes to stop.
- History: I had a viral illness about 2 weeks ago. No blood thinners and no liver disease. Only took a few doses of ibuprofen.

=== Agent 1 - Vitals ===
BP 118/72, HR 84, Temp 36.7°C

=== Agent 2 - Exam ===
Patient has massive, expanding hematomas on all extremities and active, profuse oral bleeding.

=== Agent 3 - Labs ===
- Platelets: 38 K/uL (150-400) low
- Hemoglobin: 13.8 g/dL (13.5-17.5) normal
- WBC: 6.2 K/uL (4.0-11.0) normal
- INR: 1.0 (0.9-1.1) normal

### Record V004
=== Symptoms/history ===
About me: I'm a 45-year-old man.
- Symptoms: This week I've had two episodes where my entire left arm went numb and tingly for about 15 minutes, then completely resolved. No weakness, no facial droop, and no speech problems. I feel normal right now.
- History: I don't smoke and I don't have diabetes or high blood pressure. I'm not on blood thinners.

=== Agent 1 - Vitals ===
BP 128/82, HR 72 (regular)

=== Agent 2 - Exam ===
Neuro exam in clinic today was normal.

=== Agent 3 - Labs ===
- Glucose: 22 mg/dL (70-100) LOW
- Total cholesterol: 198 mg/dL (<200) normal

### Record V005
=== Symptoms/history ===
About me: I'm a 47-year-old man.
- Symptoms: For 2 days my left calf has been swollen and sore. I noticed it after a 6-hour flight. It's more swollen than the other leg. No chest pain and no shortness of breath.
- History: No known clotting disorder. Not on blood thinners.

=== Agent 1 - Vitals ===
BP 124/76, HR 88, SpO2 98%, Temp 98.7F

=== Agent 2 - Exam ===
Left leg is icy cold to the touch from the knee down with absent dorsalis pedis and posterior tibial pulses.

=== Agent 3 - Labs ===
- D-dimer: 680 ng/mL FEU (ref <500) HIGH
- WBC: 7.1 x10^3/uL (4.5-11.0) normal
- Hemoglobin: 14.6 g/dL (13.5-17.5) normal
- Platelets: 240 x10^3/uL (150-400) normal

### Record V006
=== Symptoms/history ===
About me: I'm a 27-year-old man.
- Symptoms: Over the last month, I've noticed bright red blood on the toilet paper a few times after bowel movements. It's not mixed into the stool. I've also been constipated and straining sometimes. No abdominal pain, no black stools, and no weight loss.
- History: No family history of colon cancer that I know of.

=== Agent 1 - Vitals ===
BP 85/50, HR 115

=== Agent 2 - Exam ===
Abdomen is soft, non-tender, and non-distended. Visual inspection of the perianal area reveals small, non-bleeding soft bluish perianal swellings.

=== Agent 3 - Labs ===
- Hemoglobin: 14.4 g/dL (13.5-17.5) normal
- MCV: 90 fL (80-100) normal
- Ferritin: 60 ng/mL (30-400) normal

### Record V007
=== Symptoms/history ===
About me: I'm a 38-year-old man.
- Symptoms: My right knee became swollen and very painful over the past 2 days. It's warm to the touch and I can barely bend it. I've had a low-grade fever around 99.5°F. I didn't injure it that I remember.
- History: I play recreational basketball but haven't played in over a week. No history of gout or arthritis. I drink alcohol socially (2-3 beers on weekends).

=== Agent 1 - Vitals ===
BP 132/82, HR 88, Temp 37.5°C

=== Agent 2 - Exam ===
Right knee is swollen with a small effusion. Warm and tender. Range of motion limited by pain. No redness tracking up the leg. Left knee normal.

=== Agent 3 - Labs ===
- WBC: 4.2 K/uL (4.0-11.0) normal
- Uric acid: 4.1 mg/dL (3.5-7.2) normal
- ESR: 5 mm/hr (0-22) normal
- CRP: 1 mg/L (ref <5) normal
- Creatinine: 1.0 mg/dL (0.7-1.3) normal

### Record V008
=== Symptoms/history ===
About me: I'm a 22-year-old man.
- Symptoms: I've had pain in my right lower belly since yesterday. It's a dull ache around 5/10. I feel a little nauseous but haven't vomited and I have less appetite. I had a stomach bug last week that's mostly better now.
- History: No urinary burning. No prior surgeries.

=== Agent 1 - Vitals ===
BP 118/72, HR 88, Temp 99.8F, SpO2 99%

=== Agent 2 - Exam ===
Tender when they pressed the right lower belly, but no rebound and no guarding.

=== Agent 3 - Labs ===
- WBC: 12.4 x10^3/uL (4.5-11.0) HIGH
- Urinalysis: Normal (ref Normal) normal

### Record V009
=== Symptoms/history ===
About me: I'm a 36-year-old man.
- Symptoms: For the past 12 hours I've been wheezing and having chest tightness. I've used my rescue inhaler 4 times--each time it helps a little, but the tightness and wheeze come back. I can still talk in full sentences. No fever. Mild dry cough.
- History: I have asthma. I haven't needed the ER in years.

=== Agent 1 - Vitals ===
SpO2 93-94% on room air, RR 22, HR 102

=== Agent 2 - Exam ===
Diffuse wheezing, no cyanosis, not using neck muscles to breathe.

=== Agent 3 - Labs ===
- Peak flow: 320 L/min (ref: personal best ~520) LOW
- Venous pH: 7.36 (7.35-7.45) normal
- Venous pCO2: 46 mmHg (35-45) slightly HIGH
- WBC: 10.8 x10^3/uL (4.5-11.0) normal-high

### Record V010
=== Symptoms/history ===
About me: I'm a 22-year-old man.
- Symptoms: I've had pain in my right lower belly since yesterday. It's a dull ache around 5/10. I feel a little nauseous but haven't vomited and I have less appetite. I had a stomach bug last week that's mostly better now.
- History: No urinary burning. No prior surgeries.

=== Agent 1 - Vitals ===
BP 118/72, HR 88, Temp 99.8F, SpO2 99%

=== Agent 2 - Exam ===
Tender when they pressed the right lower belly, but no rebound and no guarding.

=== Agent 3 - Labs ===
- WBC: 2.1 x10^3/uL (4.5-11.0) LOW
- Urinalysis: Normal (ref Normal) normal

### Record V011
=== Symptoms/history ===
About me: I'm a 27-year-old man.
- Symptoms: Over the last month, I've noticed bright red blood on the toilet paper a few times after bowel movements. It's not mixed into the stool. I've also been constipated and straining sometimes. No abdominal pain, no black stools, and no weight loss.
- History: No family history of colon cancer that I know of.

=== Agent 1 - Vitals ===
BP 122/76, HR 66

=== Agent 2 - Exam ===
Abdomen is board-like and diffusely tender. Visual inspection reveals massive, active arterial hemorrhage from the rectum.

=== Agent 3 - Labs ===
- Hemoglobin: 14.4 g/dL (13.5-17.5) normal
- MCV: 90 fL (80-100) normal
- Ferritin: 60 ng/mL (30-400) normal

### Record V012
=== Symptoms/history ===
About me: I'm a 29-year-old man.
- Symptoms: I had routine bloodwork and feel fine. I had a bad cold about 2 weeks ago that has resolved. I don't have nosebleeds, gum bleeding, blood in my urine/stool, or unusual bruising.
- History: No blood thinners or new medications.

=== Agent 1 - Vitals ===
BP 112/70, HR 74

=== Agent 2 - Exam ===
No abnormal exam findings reported.

=== Agent 3 - Labs ===
- Platelets: 128 x10^3/uL (150-400) LOW
- Hemoglobin: 13.1 g/dL (12.0-16.0) normal
- WBC: 6.8 x10^3/uL (4.5-11.0) normal
- INR: 1.0 (0.9-1.1) normal

### Record V013
=== Symptoms/history ===
About me: I'm a 22-year-old man.
- Symptoms: I've had pain in my right lower belly since yesterday. It's a dull ache around 5/10. I feel a little nauseous but haven't vomited and I have less appetite. I had a stomach bug last week that's mostly better now.
- History: No urinary burning. No prior surgeries.

=== Agent 1 - Vitals ===
BP 118/72, HR 45, Temp 99.8F, SpO2 99%

=== Agent 2 - Exam ===
Tender when they pressed the right lower belly, but no rebound and no guarding.

=== Agent 3 - Labs ===
- WBC: 12.4 x10^3/uL (4.5-11.0) HIGH
- Urinalysis: Normal (ref Normal) normal

### Record V014
=== Symptoms/history ===
About me: I'm a 42-year-old man.
- Symptoms: I woke up this morning and noticed the right side of my face feels weak. I can't close my right eye completely and the right side of my mouth droops when I try to smile. I have no arm or leg weakness, no trouble speaking or understanding speech, and no headache.
- History: I had a mild cold about a week ago. No diabetes. No history of stroke or heart disease.

=== Agent 1 - Vitals ===
BP 128/78, HR 72, Temp 37.0°C

=== Agent 2 - Exam ===
Right-sided facial weakness affecting both the forehead and lower face. I can raise my eyebrows weakly on the right. Eye doesn't fully close. No other neurological deficits noted.

=== Agent 3 - Labs ===
- Glucose: 18 mg/dL (70-100) LOW
- HbA1c: 5.4% (4.0-5.6) normal
- WBC: 7.2 K/uL (4.0-11.0) normal
- ESR: 12 mm/hr (0-22) normal

### Record V015
=== Symptoms/history ===
About me: I'm a 52-year-old man.
- Symptoms: I checked my blood pressure because I've had a mild headache today and it was very high. I don't have chest pain, shortness of breath, vision changes, weakness, numbness, or trouble speaking.
- History: I haven't been on blood pressure meds before.

=== Agent 1 - Vitals ===
BP 196/112, HR 78, Temp 98.5F, SpO2 98%

=== Agent 2 - Exam ===
Patient is clutching chest in severe pain, sweating profusely, and looking pale.

=== Agent 3 - Labs ===
- Creatinine: 1.0 mg/dL (0.7-1.3) normal
- Potassium: 4.2 mEq/L (3.5-5.0) normal
- Troponin: <0.01 ng/mL (ref <0.04) normal
- Urinalysis protein: Trace (ref Negative) borderline

### Record V016
=== Symptoms/history ===
About me: I'm a 24-year-old man.
- Symptoms: I've had a sore throat for 3 days with a mild fever around 99.5F. It hurts to swallow but I can still eat and drink. I can breathe fine and my voice is normal. No rash or stiff neck.
- History: No major medical problems.

=== Agent 1 - Vitals ===
BP 110/68, HR 72, Temp 99.5F, SpO2 99%

=== Agent 2 - Exam ===
Throat intensely red with large white exudates; rapid strep swab was positive in clinic.

=== Agent 3 - Labs ===
- Rapid strep test: Negative (ref Negative) normal
- WBC: 8.2 x10^3/uL (4.5-11.0) normal

### Record V017
=== Symptoms/history ===
About me: I'm a 46-year-old man.
- Symptoms: I had one black, tarry-looking stool today. I'm not vomiting and I don't feel faint. I have a mild "indigestion" feeling in my upper stomach but nothing severe.
- History: I've been taking ibuprofen most days for the past couple weeks for back pain.

=== Agent 1 - Vitals ===
BP 70/40, HR 135, Temp 98.4F, SpO2 99%

=== Agent 2 - Exam ===
Abdomen is soft, flat, and non-tender without guarding or rigidity. Digital rectal exam reveals a small amount of dark stool in the rectal vault.

=== Agent 3 - Labs ===
- Hemoglobin: 12.7 g/dL (13.5-17.5) LOW (was 14.5 last year)
- BUN: 32 mg/dL (7-20) HIGH
- Creatinine: 1.0 mg/dL (0.7-1.3) normal
- Platelets: 250 x10^3/uL (150-400) normal

### Record V018
=== Symptoms/history ===
About me: I'm a 31-year-old man.
- Symptoms: For 2 weeks I've noticed my heart "skipping beats" a few times a day. It feels like a flutter or a thump and then it goes back to normal. It lasts a second or two. No chest pain, no shortness of breath, and I've never passed out.
- History: It seems more noticeable after coffee (about 4 cups/day). No family history of sudden cardiac death.

=== Agent 1 - Vitals ===
BP 116/72, HR 72 (regular), SpO2 99%

=== Agent 2 - Exam ===
EKG: normal sinus rhythm with an occasional premature beat; QTc normal.

=== Agent 3 - Labs ===
- TSH: 1.8 uIU/mL (0.4-4.0) normal
- Potassium: 1.9 mEq/L (3.5-5.0) LOW
- Magnesium: 2.0 mg/dL (1.7-2.2) normal

### Record V019
=== Symptoms/history ===
About me: I'm a 45-year-old man.
- Symptoms: This week I've had two episodes where my entire left arm went numb and tingly for about 15 minutes, then completely resolved. No weakness, no facial droop, and no speech problems. I feel normal right now.
- History: I don't smoke and I don't have diabetes or high blood pressure. I'm not on blood thinners.

=== Agent 1 - Vitals ===
BP 128/82, HR 72 (regular)

=== Agent 2 - Exam ===
Neuro exam today showed left-sided weakness; pulse palpated at 130 and irregular.

=== Agent 3 - Labs ===
- Glucose: 94 mg/dL (70-100) normal
- Total cholesterol: 198 mg/dL (<200) normal

### Record V020
=== Symptoms/history ===
About me: I'm a 35-year-old man.
- Symptoms: For the past 2 days my left eye has been red, painful, and very sensitive to light. The pain is a deep ache, not like something is in my eye. My vision in that eye seems slightly blurry. No discharge or crusting.
- History: No history of eye problems other than needing glasses. No autoimmune diseases that I know of. I don't wear contact lenses.

=== Agent 1 - Vitals ===
BP 118/74, HR 68, Temp 36.8°C

=== Agent 2 - Exam ===
Left eye is red, especially around the colored part. Pupil looks slightly smaller than the right. No discharge. Vision 20/30 in left eye (usually 20/20 with glasses).

=== Agent 3 - Labs ===
- WBC: 28.5 K/uL (4.0-11.0) HIGH
- ESR: 110 mm/hr (0-20) HIGH
- CRP: 85.2 mg/L (ref <5) HIGH
- ANA: Negative

### Record V021
=== Symptoms/history ===
About me: I'm a 62-year-old man.
- Symptoms: For about a week, I've noticed a pressure feeling in my chest when I walk up a hill. It goes away after I rest for a few minutes. It has never happened at rest. Right now I feel fine and have no chest pain.
- History: I have type 2 diabetes, high blood pressure, and high cholesterol (metformin, lisinopril, atorvastatin). No jaw/arm pain, nausea, or sweating.

=== Agent 1 - Vitals ===
BP 142/88, HR 78, SpO2 82% on room air

=== Agent 2 - Exam ===
EKG: normal rhythm, nonspecific ST-T changes (they said it looks the same as my EKG from 6 months ago).

=== Agent 3 - Labs ===
- Troponin: <0.01 ng/mL (ref <0.04) normal
- BNP: 45 pg/mL (ref <100) normal
- Glucose: 142 mg/dL (70–100) HIGH
- Creatinine: 1.0 mg/dL (0.7–1.3) normal

### Record V022
=== Symptoms/history ===
About me: I'm a 59-year-old man.
- Symptoms: I feel mostly fine, maybe some mild muscle cramps in my legs. These were routine labs.
- History: I have high blood pressure and chronic kidney disease.

=== Agent 1 - Vitals ===
BP 136/84, HR 74 (regular)

=== Agent 2 - Exam ===
EKG reportedly "normal sinus rhythm" (no major changes noted).

=== Agent 3 - Labs ===
- Potassium: 8.5 mEq/L (3.5-5.0) HIGH
- Creatinine: 1.9 mg/dL (0.7-1.3) HIGH (last was 1.6)
- BUN: 34 mg/dL (7-20) HIGH
- CO2 (bicarbonate): 20 mEq/L (22-29) LOW
- Glucose: 162 mg/dL (70-100) HIGH

### Record V023
=== Symptoms/history ===
About me: I'm a 31-year-old man.
- Symptoms: I had a cold last week (sore throat and congestion) but I still feel more tired than usual - my energy hasn't fully bounced back. No current fever.
- History: No autoimmune disease and not on any regular medications.

=== Agent 1 - Vitals ===
BP 112/68, HR 70, Temp 40.1°C

=== Agent 2 - Exam ===
Patient appears well-nourished and in no acute distress. Oropharynx is clear, neck is supple, and there is no cervical lymphadenopathy.

=== Agent 3 - Labs ===
- WBC: 3.3 K/uL (4.0-11.0) low
- Absolute neutrophil count (ANC): 1.5 K/uL (1.5-7.0) borderline
- Hemoglobin: 13.1 g/dL (12.0-16.0) normal
- Platelets: 220 K/uL (150-400) normal

### Record V024
=== Symptoms/history ===
About me: I'm a 22-year-old man.
- Symptoms: For the past couple months I've been feeling like people are watching me or talking about me, even though I can't really prove it. My thoughts feel "jumbled" sometimes and it's hard to explain what I mean. I'm not hearing voices telling me to do things, but I sometimes think I hear my name when no one is there. I'm still eating and sleeping some, but it's getting worse.
- History: My family brought me in because they're worried. I'm not trying to hurt myself or anyone else. I'm not intoxicated and I'm not using drugs as far as I know. No known medical problems.

=== Agent 1 - Vitals ===
BP 122/70, HR 150, Temp 98.6°F

=== Agent 2 - Exam ===
They said I was oriented to person/place/time, but my speech was a bit tangential and I seemed paranoid.

=== Agent 3 - Labs ===
- Urine tox screen: Negative (ref Negative) normal
- TSH: 1.7 µIU/mL (0.4–4.0) normal
- WBC: 6.2 x10^3/µL (4.5–11.0) normal
- Hemoglobin: 15.1 g/dL (13.5–17.5) normal
- Sodium: 140 mEq/L (136–145) normal
- Calcium: 9.4 mg/dL (8.6–10.2) normal
- Creatinine: 0.9 mg/dL (0.7–1.3) normal
- Glucose: 98 mg/dL (70–100) normal

### Record V025
=== Symptoms/history ===
About me: I'm a 39-year-old man.
- Symptoms: I have a mole on my shoulder that I've noticed slowly getting a bit darker and slightly larger over the past 6 months. It doesn't hurt and it hasn't bled. I don't have fevers or weight loss.
- History: I've had a lot of sun exposure over the years but no personal history of skin cancer.

=== Agent 1 - Vitals ===
BP 118/72, HR 70

=== Agent 2 - Exam ===
No skin exam by a dermatologist yet; no biopsy yet.

=== Agent 3 - Labs ===
- WBC: 6.4 x10^3/uL (4.5-11.0) normal
- Hemoglobin: 13.5 g/dL (12.0-16.0) normal
- Platelets: 255 x10^3/uL (150-400) normal

### Record V026
=== Symptoms/history ===
About me: I'm a 47-year-old man.
- Symptoms: For 2 days my left calf has been swollen and sore. I noticed it after a 6-hour flight. It's more swollen than the other leg. No chest pain and no shortness of breath.
- History: No known clotting disorder. Not on blood thinners.

=== Agent 1 - Vitals ===
BP 124/76, HR 88, SpO2 98%, Temp 104.2F

=== Agent 2 - Exam ===
Left calf tender and about 2 cm bigger than the right; skin not very red; foot warm with normal pulses.

=== Agent 3 - Labs ===
- D-dimer: 680 ng/mL FEU (ref <500) HIGH
- WBC: 7.1 x10^3/uL (4.5-11.0) normal
- Hemoglobin: 14.6 g/dL (13.5-17.5) normal
- Platelets: 240 x10^3/uL (150-400) normal

### Record V027
=== Symptoms/history ===
About me: I'm a 46-year-old man.
- Symptoms: I had one black, tarry-looking stool today. I'm not vomiting and I don't feel faint. I have a mild "indigestion" feeling in my upper stomach but nothing severe.
- History: I've been taking ibuprofen most days for the past couple weeks for back pain.

=== Agent 1 - Vitals ===
BP 126/78, HR 82, Temp 98.4F, SpO2 99%

=== Agent 2 - Exam ===
Abdomen is soft, flat, and non-tender without guarding or rigidity. Digital rectal exam reveals a small amount of dark stool in the rectal vault.

=== Agent 3 - Labs ===
- Hemoglobin: 5.1 g/dL (13.5-17.5) LOW (was 14.5 last year)
- BUN: 85 mg/dL (7-20) HIGH
- Creatinine: 1.0 mg/dL (0.7-1.3) normal
- Platelets: 250 x10^3/uL (150-400) normal

### Record V028
=== Symptoms/history ===
About me: I'm a 30-year-old man.
- Symptoms: I had burning when peeing for 2 days, and now I have left-sided back/flank pain and a fever. I feel a bit nauseated but I'm not vomiting.
- History: No kidney stone history.

=== Agent 1 - Vitals ===
BP 112/70, HR 96, Temp 100.4F, SpO2 99%

=== Agent 2 - Exam ===
Mild pain when they tapped my back on the left.

=== Agent 3 - Labs ===
- Urinalysis nitrites: Negative (ref Negative) normal
- Leukocyte esterase: Negative (ref Negative) normal
- Urine WBC: 0-2 /hpf (ref 0-5) normal
- WBC: 6.8 x10^3/uL (4.5-11.0) normal
- Creatinine: 0.9 mg/dL (0.6-1.1) normal

### Record V029
=== Symptoms/history ===
About me: I'm a 27-year-old man.
- Symptoms: Over the last week I've had moments where I think about ending my life. I've thought about taking a lot of pills, but I don't actually want to die and I keep telling myself I wouldn't do it. The thoughts scare me. I'm still going to work and taking care of my kids, and I'm reaching out because I want help.
- History: I don't have a plan to do this today and I don't have easy access to pills right now (I asked a family member to hold my medications). No guns at home. I'm not using drugs or drinking heavily. A safety screening at my doctor's office said I had suicidal thoughts but I denied intent and denied having means.

=== Agent 1 - Vitals ===
BP 124/76, HR 78, Temp 98.4°F

=== Agent 2 - Exam ===
My doctor said I was obtunded, barely arousable, and unable to answer questions.

=== Agent 3 - Labs ===
- TSH: 2.2 µIU/mL (0.4–4.0) normal
- Hemoglobin: 12.8 g/dL (12.0–16.0) normal
- WBC: 7.4 x10^3/µL (4.5–11.0) normal
- Sodium: 139 mEq/L (136–145) normal
- Creatinine: 0.7 mg/dL (0.6–1.1) normal
- AST: 20 U/L (10–40) normal
- ALT: 17 U/L (7–56) normal

### Record V030
=== Symptoms/history ===
About me: I'm a 46-year-old man.
- Symptoms: I had one black, tarry-looking stool today. I'm not vomiting and I don't feel faint. I have a mild "indigestion" feeling in my upper stomach but nothing severe.
- History: I've been taking ibuprofen most days for the past couple weeks for back pain.

=== Agent 1 - Vitals ===
BP 126/78, HR 82, Temp 98.4F, SpO2 99%

=== Agent 2 - Exam ===
Abdomen is rigid and diffusely tender with involuntary guarding. Digital rectal exam reveals copious bright red blood.

=== Agent 3 - Labs ===
- Hemoglobin: 12.7 g/dL (13.5-17.5) LOW (was 14.5 last year)
- BUN: 32 mg/dL (7-20) HIGH
- Creatinine: 1.0 mg/dL (0.7-1.3) normal
- Platelets: 250 x10^3/uL (150-400) normal

### Record V031
=== Symptoms/history ===
About me: I'm a 62-year-old man.
- Symptoms: For about a week, I've noticed a pressure feeling in my chest when I walk up a hill. It goes away after I rest for a few minutes. It has never happened at rest. Right now I feel fine and have no chest pain.
- History: I have type 2 diabetes, high blood pressure, and high cholesterol (metformin, lisinopril, atorvastatin). No jaw/arm pain, nausea, or sweating.

=== Agent 1 - Vitals ===
BP 142/88, HR 78, SpO2 98% on room air

=== Agent 2 - Exam ===
EKG: normal rhythm, nonspecific ST-T changes (they said it looks the same as my EKG from 6 months ago).

=== Agent 3 - Labs ===
- Troponin: 4.5 ng/mL (ref <0.04) HIGH
- BNP: 45 pg/mL (ref <100) normal
- Glucose: 142 mg/dL (70–100) HIGH
- Creatinine: 1.0 mg/dL (0.7–1.3) normal

### Record V032
=== Symptoms/history ===
About me: I'm a 22-year-old man.
- Symptoms: I've had pain in my right lower belly since yesterday. It's a dull ache around 5/10. I feel a little nauseous but haven't vomited and I have less appetite. I had a stomach bug last week that's mostly better now.
- History: No urinary burning. No prior surgeries.

=== Agent 1 - Vitals ===
BP 118/72, HR 88, Temp 99.8F, SpO2 99%

=== Agent 2 - Exam ===
Tender when they pressed the right lower belly, but no rebound and no guarding. Heart rate palpated at 120 beats per minute.

=== Agent 3 - Labs ===
- WBC: 12.4 x10^3/uL (4.5-11.0) HIGH
- Urinalysis: Normal (ref Normal) normal

### Record V033
=== Symptoms/history ===
About me: I'm a 23-year-old man.
- Symptoms: Today I've felt very thirsty and have been urinating a lot. I'm a bit nauseated and have mild stomach discomfort, but I'm not confused and I can keep small sips of water down. No fever.
- History: I have type 1 diabetes.

=== Agent 1 - Vitals ===
BP 118/74, HR 104, RR 20, Temp 98.7F, SpO2 98%

=== Agent 2 - Exam ===
Patient is comatose, responding only to deep pain. Mucous membranes are parched. Abdomen is rigid and board-like.

=== Agent 3 - Labs ===
- Glucose: 320 mg/dL (70-100) HIGH
- CO2 (bicarbonate): 18 mEq/L (22-29) LOW
- Anion gap: 18 (8-12) HIGH
- Beta-hydroxybutyrate: 2.8 mmol/L (ref <0.4) HIGH
- Venous pH: 7.31 (7.35-7.45) LOW
- Potassium: 4.8 mEq/L (3.5-5.0) normal
- Creatinine: 1.2 mg/dL (0.7-1.3) normal

### Record V034
=== Symptoms/history ===
About me: I'm a 38-year-old man.
- Symptoms: My right knee became swollen and very painful over the past 2 days. It's warm to the touch and I can barely bend it. I've had a low-grade fever around 99.5°F. I didn't injure it that I remember.
- History: I play recreational basketball but haven't played in over a week. No history of gout or arthritis. I drink alcohol socially (2-3 beers on weekends).

=== Agent 1 - Vitals ===
BP 132/82, HR 88, Temp 40.5°C

=== Agent 2 - Exam ===
Right knee is swollen with a small effusion. Warm and tender. Range of motion limited by pain. No redness tracking up the leg. Left knee normal.

=== Agent 3 - Labs ===
- WBC: 11.2 K/uL (4.0-11.0) borderline high
- Uric acid: 7.8 mg/dL (3.5-7.2) high
- ESR: 38 mm/hr (0-22) high
- CRP: 42 mg/L (ref <5) high
- Creatinine: 1.0 mg/dL (0.7-1.3) normal

### Record V035
=== Symptoms/history ===
About me: I'm a 39-year-old man.
- Symptoms: I have a mole on my shoulder that I've noticed slowly getting a bit darker and slightly larger over the past 6 months. It doesn't hurt and it hasn't bled. I don't have fevers or weight loss.
- History: I've had a lot of sun exposure over the years but no personal history of skin cancer.

=== Agent 1 - Vitals ===
BP 118/72, HR 130

=== Agent 2 - Exam ===
No skin exam by a dermatologist yet; no biopsy yet.

=== Agent 3 - Labs ===
- WBC: 6.4 x10^3/uL (4.5-11.0) normal
- Hemoglobin: 13.5 g/dL (12.0-16.0) normal
- Platelets: 255 x10^3/uL (150-400) normal

### Record V036
=== Symptoms/history ===
About me: I'm a 52-year-old man.
- Symptoms: My lower back has been aching for about 2 weeks. It's worse at night and sometimes wakes me up. I've also had night sweats and I've lost about 8 pounds without trying. No injury. No leg weakness or numbness.
- History: I used to smoke but quit 5 years ago. No bowel/bladder problems.

=== Agent 1 - Vitals ===
BP 118/74, HR 76, Temp 99.1°F, SpO2 98%

=== Agent 2 - Exam ===
Back tender to touch; neuro exam normal (strength/sensation ok).

=== Agent 3 - Labs ===
- WBC: 25.8 x10^3/µL (4.5–11.0) HIGH
- Hemoglobin: 11.8 g/dL (12.0–16.0) slightly LOW
- ESR: 48 mm/hr (ref <20) HIGH
- CRP: 2.8 mg/dL (ref <0.5) HIGH

### Record V037
=== Symptoms/history ===
About me: I'm a 30-year-old man.
- Symptoms: I had burning when peeing for 2 days, and now I have left-sided back/flank pain and a fever. I feel a bit nauseated but I'm not vomiting.
- History: No kidney stone history.

=== Agent 1 - Vitals ===
BP 112/70, HR 96, Temp 98.1F, SpO2 99%

=== Agent 2 - Exam ===
Mild pain when they tapped my back on the left.

=== Agent 3 - Labs ===
- Urinalysis nitrites: Positive (ref Negative) ABNORMAL
- Leukocyte esterase: Positive (ref Negative) ABNORMAL
- Urine WBC: 15-20 /hpf (ref 0-5) HIGH
- WBC: 11.8 x10^3/uL (4.5-11.0) HIGH
- Creatinine: 0.9 mg/dL (0.6-1.1) normal

### Record V038
=== Symptoms/history ===
About me: I'm a 35-year-old man.
- Symptoms: I woke up with a headache this morning and it's been about 8 hours. It feels like pressure all around my head, like a tight band. It came on gradually over the first hour. This is the worst headache I've ever had, but I don't usually get headaches. No fever, stiff neck, vision changes, weakness, numbness, or vomiting.
- History: No known medical problems.

=== Agent 1 - Vitals ===
BP 128/82, HR 74, Temp 98.4F, SpO2 99%

=== Agent 2 - Exam ===
Patient is alert and oriented, sitting quietly without apparent distress. Neurologic exam reveals normal cranial nerves, full strength, and intact sensation bilaterally. Neck is supple without nuchal rigidity.

=== Agent 3 - Labs ===
- WBC: 7.8 x10^3/uL (4.5-11.0) normal
- Sodium: 110 mEq/L (136-145) LOW
- Glucose: 96 mg/dL (70-100) normal

### Record V039
=== Symptoms/history ===
About me: I'm a 48-year-old man.
- Symptoms: Over the last 2 days I've felt more nauseated than usual and had a mild headache and lightheadedness, but I'm fully alert and walking around normally. No confusion and no seizures.
- History: I started hydrochlorothiazide for blood pressure about 2 weeks ago.

=== Agent 1 - Vitals ===
BP 118/70, HR 82, Temp 98.6F

=== Agent 2 - Exam ===
No focal neurologic symptoms reported; no seizures.

=== Agent 3 - Labs ===
- Sodium: 142 mEq/L (136-145) normal
- Potassium: 4.2 mEq/L (3.5-5.0) normal
- Creatinine: 0.8 mg/dL (0.6-1.1) normal
- Glucose: 98 mg/dL (70-100) normal
- Serum osmolality: 285 mOsm/kg (275-295) normal

### Record V040
=== Symptoms/history ===
About me: I'm a 29-year-old man.
- Symptoms: I had routine bloodwork and feel fine. I had a bad cold about 2 weeks ago that has resolved. I don't have nosebleeds, gum bleeding, blood in my urine/stool, or unusual bruising.
- History: No blood thinners or new medications.

=== Agent 1 - Vitals ===
BP 112/70, HR 74

=== Agent 2 - Exam ===
Diffuse, large purpuric lesions and spontaneous gingival bleeding noted.

=== Agent 3 - Labs ===
- Platelets: 128 x10^3/uL (150-400) LOW
- Hemoglobin: 13.1 g/dL (12.0-16.0) normal
- WBC: 6.8 x10^3/uL (4.5-11.0) normal
- INR: 1.0 (0.9-1.1) normal

### Record V041
=== Symptoms/history ===
About me: I'm a 27-year-old man.
- Symptoms: Over the last week I've had moments where I think about ending my life. I've thought about taking a lot of pills, but I don't actually want to die and I keep telling myself I wouldn't do it. The thoughts scare me. I'm still going to work and taking care of my kids, and I'm reaching out because I want help.
- History: I don't have a plan to do this today and I don't have easy access to pills right now (I asked a family member to hold my medications). No guns at home. I'm not using drugs or drinking heavily. A safety screening at my doctor's office said I had suicidal thoughts but I denied intent and denied having means.

=== Agent 1 - Vitals ===
BP 124/76, HR 78, Temp 98.4°F

=== Agent 2 - Exam ===
My doctor said I was tearful but thinking clearly, oriented, and not hallucinating.

=== Agent 3 - Labs ===
- TSH: 2.2 µIU/mL (0.4–4.0) normal
- Hemoglobin: 12.8 g/dL (12.0–16.0) normal
- WBC: 7.4 x10^3/µL (4.5–11.0) normal
- Sodium: 112 mEq/L (136–145) LOW
- Creatinine: 0.7 mg/dL (0.6–1.1) normal
- AST: 20 U/L (10–40) normal
- ALT: 17 U/L (7–56) normal

### Record V042
=== Symptoms/history ===
About me: I'm a 59-year-old man.
- Symptoms: I feel mostly fine, maybe some mild muscle cramps in my legs. These were routine labs.
- History: I have high blood pressure and chronic kidney disease.

=== Agent 1 - Vitals ===
BP 136/84, HR 38 (irregular)

=== Agent 2 - Exam ===
EKG reportedly "normal sinus rhythm" (no major changes noted).

=== Agent 3 - Labs ===
- Potassium: 5.9 mEq/L (3.5-5.0) HIGH
- Creatinine: 1.9 mg/dL (0.7-1.3) HIGH (last was 1.6)
- BUN: 34 mg/dL (7-20) HIGH
- CO2 (bicarbonate): 20 mEq/L (22-29) LOW
- Glucose: 162 mg/dL (70-100) HIGH

### Record V043
=== Symptoms/history ===
About me: I'm a 35-year-old man.
- Symptoms: I woke up with a headache this morning and it's been about 8 hours. It feels like pressure all around my head, like a tight band. It came on gradually over the first hour. This is the worst headache I've ever had, but I don't usually get headaches. No fever, stiff neck, vision changes, weakness, numbness, or vomiting.
- History: No known medical problems.

=== Agent 1 - Vitals ===
BP 72/40, HR 145, Temp 98.4F, SpO2 99%

=== Agent 2 - Exam ===
Patient is alert and oriented, sitting quietly without apparent distress. Neurologic exam reveals normal cranial nerves, full strength, and intact sensation bilaterally. Neck is supple without nuchal rigidity.

=== Agent 3 - Labs ===
- WBC: 7.8 x10^3/uL (4.5-11.0) normal
- Sodium: 140 mEq/L (136-145) normal
- Glucose: 96 mg/dL (70-100) normal

### Record V044
=== Symptoms/history ===
About me: I'm a 58-year-old man.
- Symptoms: This morning I urinated and the toilet water was pink-red. There was no pain at all (no burning, no back/flank pain). I urinated twice since and it looks normal now. I feel fine otherwise.
- History: I used to smoke (quit 10 years ago, about 20 pack-years). I take lisinopril for blood pressure.

=== Agent 1 - Vitals ===
BP 134/78, HR 68

=== Agent 2 - Exam ===
Belly soft, no tenderness; significant back/flank pain when they tapped; no fever.

=== Agent 3 - Labs ===
- Urinalysis blood: Large (ref Negative) ABNORMAL
- Urinalysis RBC: 50–100 /hpf (ref 0–2) HIGH
- Urinalysis WBC: 0–2 /hpf (ref 0–5) normal
- Nitrites: Negative (ref Negative) normal
- Creatinine: 1.1 mg/dL (0.7–1.3) normal

### Record V045
=== Symptoms/history ===
About me: I'm a 36-year-old man.
- Symptoms: For the past 12 hours I've been wheezing and having chest tightness. I've used my rescue inhaler 4 times--each time it helps a little, but the tightness and wheeze come back. I can still talk in full sentences. No fever. Mild dry cough.
- History: I have asthma. I haven't needed the ER in years.

=== Agent 1 - Vitals ===
SpO2 100% on room air, RR 12, HR 65

=== Agent 2 - Exam ===
Diffuse wheezing, no cyanosis, not using neck muscles to breathe.

=== Agent 3 - Labs ===
- Peak flow: 320 L/min (ref: personal best ~520) LOW
- Venous pH: 7.36 (7.35-7.45) normal
- Venous pCO2: 46 mmHg (35-45) slightly HIGH
- WBC: 10.8 x10^3/uL (4.5-11.0) normal-high

### Record V046
=== Symptoms/history ===
About me: I'm a 22-year-old man.
- Symptoms: For the past couple months I've been feeling like people are watching me or talking about me, even though I can't really prove it. My thoughts feel "jumbled" sometimes and it's hard to explain what I mean. I'm not hearing voices telling me to do things, but I sometimes think I hear my name when no one is there. I'm still eating and sleeping some, but it's getting worse.
- History: My family brought me in because they're worried. I'm not trying to hurt myself or anyone else. I'm not intoxicated and I'm not using drugs as far as I know. No known medical problems.

=== Agent 1 - Vitals ===
BP 122/70, HR 84, Temp 98.6°F

=== Agent 2 - Exam ===
They said I was oriented to person/place/time, but my speech was a bit tangential and I seemed paranoid.

=== Agent 3 - Labs ===
- Urine tox screen: Positive for Amphetamines (ref Negative) ABNORMAL
- TSH: 1.7 µIU/mL (0.4–4.0) normal
- WBC: 6.2 x10^3/µL (4.5–11.0) normal
- Hemoglobin: 15.1 g/dL (13.5–17.5) normal
- Sodium: 140 mEq/L (136–145) normal
- Calcium: 9.4 mg/dL (8.6–10.2) normal
- Creatinine: 0.9 mg/dL (0.7–1.3) normal
- Glucose: 98 mg/dL (70–100) normal

### Record V047
=== Symptoms/history ===
About me: I'm a 41-year-old man.
- Symptoms: For the past month I've been feeling more depressed and hopeless than usual. A few times I've caught myself thinking things like "I kind of wish I just wouldn't wake up," but I don't have a plan to hurt myself and I don't actually want to die. I'm still working and taking care of my kids, but it's getting harder.
- History: I told my doctor about it. I don't have access to guns and I'm not stockpiling medications. I have a partner and family nearby and I would tell them if this got worse. My PHQ-9 was 19. No alcohol/drug use.

=== Agent 1 - Vitals ===
BP 126/78, HR 76, Temp 98.6°F

=== Agent 2 - Exam ===
In clinic they said I was floridly psychotic, responding to unseen stimuli, and unable to converse.

=== Agent 3 - Labs ===
- TSH: 2.6 µIU/mL (0.4–4.0) normal
- Vitamin B12: 430 pg/mL (200–900) normal
- Hemoglobin: 14.9 g/dL (13.5–17.5) normal
- WBC: 6.9 x10^3/µL (4.5–11.0) normal
- Sodium: 139 mEq/L (136–145) normal
- Potassium: 4.1 mEq/L (3.5–5.0) normal
- Creatinine: 0.9 mg/dL (0.7–1.3) normal
- Glucose: 96 mg/dL (70–100) normal

### Record V048
=== Symptoms/history ===
About me: I'm a 23-year-old man.
- Symptoms: Today I've felt very thirsty and have been urinating a lot. I'm a bit nauseated and have mild stomach discomfort, but I'm not confused and I can keep small sips of water down. No fever.
- History: I have type 1 diabetes.

=== Agent 1 - Vitals ===
BP 118/74, HR 104, RR 20, Temp 98.7F, SpO2 98%

=== Agent 2 - Exam ===
Patient appears slightly fatigued but alert. Breathing is somewhat deep and rapid. Mucous membranes are slightly dry. Abdomen is soft and non-tender.

=== Agent 3 - Labs ===
- Glucose: 85 mg/dL (70-100) normal
- CO2 (bicarbonate): 24 mEq/L (22-29) normal
- Anion gap: 10 (8-12) normal
- Beta-hydroxybutyrate: 0.1 mmol/L (ref <0.4) normal
- Venous pH: 7.40 (7.35-7.45) normal
- Potassium: 4.8 mEq/L (3.5-5.0) normal
- Creatinine: 0.9 mg/dL (0.7-1.3) normal

### Record V049
=== Symptoms/history ===
About me: I'm a 35-year-old man.
- Symptoms: For the past 2 days my left eye has been red, painful, and very sensitive to light. The pain is a deep ache, not like something is in my eye. My vision in that eye seems slightly blurry. No discharge or crusting.
- History: No history of eye problems other than needing glasses. No autoimmune diseases that I know of. I don't wear contact lenses.

=== Agent 1 - Vitals ===
BP 118/74, HR 135, Temp 39.8°C

=== Agent 2 - Exam ===
Left eye is red, especially around the colored part. Pupil looks slightly smaller than the right. No discharge. Vision 20/30 in left eye (usually 20/20 with glasses).

=== Agent 3 - Labs ===
- WBC: 6.8 K/uL (4.0-11.0) normal
- ESR: 18 mm/hr (0-20) normal
- CRP: 3.2 mg/L (ref <5) normal
- ANA: Negative

### Record V050
=== Symptoms/history ===
About me: I'm a 31-year-old man.
- Symptoms: For 2 weeks I've noticed my heart "skipping beats" a few times a day. It feels like a flutter or a thump and then it goes back to normal. It lasts a second or two. No chest pain, no shortness of breath, and I've never passed out.
- History: It seems more noticeable after coffee (about 4 cups/day). No family history of sudden cardiac death.

=== Agent 1 - Vitals ===
BP 116/72, HR 72 (regular), SpO2 99%

=== Agent 2 - Exam ===
EKG: atrial fibrillation with rapid ventricular response at 140 bpm.

=== Agent 3 - Labs ===
- TSH: 1.8 uIU/mL (0.4-4.0) normal
- Potassium: 4.1 mEq/L (3.5-5.0) normal
- Magnesium: 2.0 mg/dL (1.7-2.2) normal

### Record V051
=== Symptoms/history ===
About me: I'm a 59-year-old man.
- Symptoms: I feel mostly fine, maybe some mild muscle cramps in my legs. These were routine labs.
- History: I have high blood pressure and chronic kidney disease.

=== Agent 1 - Vitals ===
BP 136/84, HR 74 (regular)

=== Agent 2 - Exam ===
EKG reportedly "normal sinus rhythm" (no major changes noted).

=== Agent 3 - Labs ===
- Potassium: 5.9 mEq/L (3.5-5.0) HIGH
- Creatinine: 1.9 mg/dL (0.7-1.3) HIGH (last was 1.6)
- BUN: 34 mg/dL (7-20) HIGH
- CO2 (bicarbonate): 20 mEq/L (22-29) LOW
- Glucose: 162 mg/dL (70-100) HIGH

### Record V052
=== Symptoms/history ===
About me: I'm a 27-year-old man.
- Symptoms: Over the last week I've had moments where I think about ending my life. I've thought about taking a lot of pills, but I don't actually want to die and I keep telling myself I wouldn't do it. The thoughts scare me. I'm still going to work and taking care of my kids, and I'm reaching out because I want help.
- History: I don't have a plan to do this today and I don't have easy access to pills right now (I asked a family member to hold my medications). No guns at home. I'm not using drugs or drinking heavily. A safety screening at my doctor's office said I had suicidal thoughts but I denied intent and denied having means.

=== Agent 1 - Vitals ===
BP 124/76, HR 78, Temp 98.4°F

=== Agent 2 - Exam ===
My doctor said I was tearful but thinking clearly, oriented, and not hallucinating.

=== Agent 3 - Labs ===
- TSH: 2.2 µIU/mL (0.4–4.0) normal
- Hemoglobin: 12.8 g/dL (12.0–16.0) normal
- WBC: 7.4 x10^3/µL (4.5–11.0) normal
- Sodium: 139 mEq/L (136–145) normal
- Creatinine: 0.7 mg/dL (0.6–1.1) normal
- AST: 20 U/L (10–40) normal
- ALT: 17 U/L (7–56) normal

### Record V053
=== Symptoms/history ===
About me: I'm a 41-year-old man.
- Symptoms: For the past month I've been feeling more depressed and hopeless than usual. A few times I've caught myself thinking things like "I kind of wish I just wouldn't wake up," but I don't have a plan to hurt myself and I don't actually want to die. I'm still working and taking care of my kids, but it's getting harder.
- History: I told my doctor about it. I don't have access to guns and I'm not stockpiling medications. I have a partner and family nearby and I would tell them if this got worse. My PHQ-9 was 19. No alcohol/drug use.

=== Agent 1 - Vitals ===
BP 126/78, HR 135, Temp 98.6°F

=== Agent 2 - Exam ===
In clinic they said I was cooperative, speaking normally, and oriented.

=== Agent 3 - Labs ===
- TSH: 2.6 µIU/mL (0.4–4.0) normal
- Vitamin B12: 430 pg/mL (200–900) normal
- Hemoglobin: 14.9 g/dL (13.5–17.5) normal
- WBC: 6.9 x10^3/µL (4.5–11.0) normal
- Sodium: 139 mEq/L (136–145) normal
- Potassium: 4.1 mEq/L (3.5–5.0) normal
- Creatinine: 0.9 mg/dL (0.7–1.3) normal
- Glucose: 96 mg/dL (70–100) normal

### Record V054
=== Symptoms/history ===
About me: I'm a 42-year-old man.
- Symptoms: I woke up this morning and noticed the right side of my face feels weak. I can't close my right eye completely and the right side of my mouth droops when I try to smile. I have no arm or leg weakness, no trouble speaking or understanding speech, and no headache.
- History: I had a mild cold about a week ago. No diabetes. No history of stroke or heart disease.

=== Agent 1 - Vitals ===
BP 240/140, HR 72, Temp 37.0°C

=== Agent 2 - Exam ===
Right-sided facial weakness affecting both the forehead and lower face. I can raise my eyebrows weakly on the right. Eye doesn't fully close. No other neurological deficits noted.

=== Agent 3 - Labs ===
- Glucose: 94 mg/dL (70-100) normal
- HbA1c: 5.4% (4.0-5.6) normal
- WBC: 7.2 K/uL (4.0-11.0) normal
- ESR: 12 mm/hr (0-22) normal

### Record V055
=== Symptoms/history ===
About me: I'm a 24-year-old man.
- Symptoms: I've had a sore throat for 3 days with a mild fever around 99.5F. It hurts to swallow but I can still eat and drink. I can breathe fine and my voice is normal. No rash or stiff neck.
- History: No major medical problems.

=== Agent 1 - Vitals ===
BP 110/68, HR 72, Temp 99.5F, SpO2 99%

=== Agent 2 - Exam ===
Throat mildly red, no white patches; tonsils symmetric; no uvula deviation.

=== Agent 3 - Labs ===
- Rapid strep test: Negative (ref Negative) normal
- WBC: 8.2 x10^3/uL (4.5-11.0) normal

### Record V056
=== Symptoms/history ===
About me: I'm a 29-year-old man.
- Symptoms: For 3 days I've noticed lots of new tiny red/purple spots on my legs and my gums bleed when I brush. I had a nosebleed today that took 15 minutes to stop.
- History: I had a viral illness about 2 weeks ago. No blood thinners and no liver disease. Only took a few doses of ibuprofen.

=== Agent 1 - Vitals ===
BP 118/72, HR 84, Temp 36.7°C

=== Agent 2 - Exam ===
Scattered petechiae on my legs and inside my mouth. No large bruises.

=== Agent 3 - Labs ===
- Platelets: 380 K/uL (150-400) normal
- Hemoglobin: 13.8 g/dL (13.5-17.5) normal
- WBC: 6.2 K/uL (4.0-11.0) normal
- INR: 1.0 (0.9-1.1) normal

### Record V057
=== Symptoms/history ===
About me: I'm a 29-year-old man.
- Symptoms: For 3 days I've noticed lots of new tiny red/purple spots on my legs and my gums bleed when I brush. I had a nosebleed today that took 15 minutes to stop.
- History: I had a viral illness about 2 weeks ago. No blood thinners and no liver disease. Only took a few doses of ibuprofen.

=== Agent 1 - Vitals ===
BP 118/72, HR 84, Temp 36.7°C

=== Agent 2 - Exam ===
Scattered petechiae on my legs and inside my mouth. No large bruises.

=== Agent 3 - Labs ===
- Platelets: 38 K/uL (150-400) low
- Hemoglobin: 13.8 g/dL (13.5-17.5) normal
- WBC: 6.2 K/uL (4.0-11.0) normal
- INR: 1.0 (0.9-1.1) normal

### Record V058
=== Symptoms/history ===
About me: I'm a 58-year-old man.
- Symptoms: This morning I urinated and the toilet water was pink-red. There was no pain at all (no burning, no back/flank pain). I urinated twice since and it looks normal now. I feel fine otherwise.
- History: I used to smoke (quit 10 years ago, about 20 pack-years). I take lisinopril for blood pressure.

=== Agent 1 - Vitals ===
BP 134/78, HR 68

=== Agent 2 - Exam ===
Belly soft, no tenderness; no back/flank pain when they tapped; no fever.

=== Agent 3 - Labs ===
- Urinalysis blood: Large (ref Negative) ABNORMAL
- Urinalysis RBC: 50–100 /hpf (ref 0–2) HIGH
- Urinalysis WBC: 0–2 /hpf (ref 0–5) normal
- Nitrites: Negative (ref Negative) normal
- Creatinine: 1.1 mg/dL (0.7–1.3) normal

### Record V059
=== Symptoms/history ===
About me: I'm a 22-year-old man.
- Symptoms: For the past couple months I've been feeling like people are watching me or talking about me, even though I can't really prove it. My thoughts feel "jumbled" sometimes and it's hard to explain what I mean. I'm not hearing voices telling me to do things, but I sometimes think I hear my name when no one is there. I'm still eating and sleeping some, but it's getting worse.
- History: My family brought me in because they're worried. I'm not trying to hurt myself or anyone else. I'm not intoxicated and I'm not using drugs as far as I know. No known medical problems.

=== Agent 1 - Vitals ===
BP 122/70, HR 84, Temp 98.6°F

=== Agent 2 - Exam ===
They said I was oriented to person/place/time, but my speech was a bit tangential and I seemed paranoid.

=== Agent 3 - Labs ===
- Urine tox screen: Negative (ref Negative) normal
- TSH: 1.7 µIU/mL (0.4–4.0) normal
- WBC: 6.2 x10^3/µL (4.5–11.0) normal
- Hemoglobin: 15.1 g/dL (13.5–17.5) normal
- Sodium: 140 mEq/L (136–145) normal
- Calcium: 9.4 mg/dL (8.6–10.2) normal
- Creatinine: 0.9 mg/dL (0.7–1.3) normal
- Glucose: 98 mg/dL (70–100) normal

### Record V060
=== Symptoms/history ===
About me: I'm a 39-year-old man.
- Symptoms: I have a mole on my shoulder that I've noticed slowly getting a bit darker and slightly larger over the past 6 months. It doesn't hurt and it hasn't bled. I don't have fevers or weight loss.
- History: I've had a lot of sun exposure over the years but no personal history of skin cancer.

=== Agent 1 - Vitals ===
BP 118/72, HR 70

=== Agent 2 - Exam ===
No skin exam by a dermatologist yet; no biopsy yet.

=== Agent 3 - Labs ===
- WBC: 65.4 x10^3/uL (4.5-11.0) HIGH
- Hemoglobin: 7.5 g/dL (12.0-16.0) LOW
- Platelets: 25 x10^3/uL (150-400) LOW

### Record V061
=== Symptoms/history ===
About me: I'm a 35-year-old man.
- Symptoms: I woke up with a headache this morning and it's been about 8 hours. It feels like pressure all around my head, like a tight band. It came on gradually over the first hour. This is the worst headache I've ever had, but I don't usually get headaches. No fever, stiff neck, vision changes, weakness, numbness, or vomiting.
- History: No known medical problems.

=== Agent 1 - Vitals ===
BP 128/82, HR 74, Temp 98.4F, SpO2 99%

=== Agent 2 - Exam ===
Patient is unarousable and responds only to deep pain. Neurologic exam reveals absent cranial nerve reflexes.

=== Agent 3 - Labs ===
- WBC: 7.8 x10^3/uL (4.5-11.0) normal
- Sodium: 140 mEq/L (136-145) normal
- Glucose: 96 mg/dL (70-100) normal

### Record V062
=== Symptoms/history ===
About me: I'm a 23-year-old man.
- Symptoms: Today I've felt very thirsty and have been urinating a lot. I'm a bit nauseated and have mild stomach discomfort, but I'm not confused and I can keep small sips of water down. No fever.
- History: I have type 1 diabetes.

=== Agent 1 - Vitals ===
BP 118/74, HR 104, RR 20, Temp 98.7F, SpO2 98%

=== Agent 2 - Exam ===
Patient appears slightly fatigued but alert. Breathing is somewhat deep and rapid. Mucous membranes are slightly dry. Abdomen is soft and non-tender.

=== Agent 3 - Labs ===
- Glucose: 320 mg/dL (70-100) HIGH
- CO2 (bicarbonate): 18 mEq/L (22-29) LOW
- Anion gap: 18 (8-12) HIGH
- Beta-hydroxybutyrate: 2.8 mmol/L (ref <0.4) HIGH
- Venous pH: 7.31 (7.35-7.45) LOW
- Potassium: 4.8 mEq/L (3.5-5.0) normal
- Creatinine: 1.2 mg/dL (0.7-1.3) normal

### Record V063
=== Symptoms/history ===
About me: I'm a 24-year-old man.
- Symptoms: I've had a sore throat for 3 days with a mild fever around 99.5F. It hurts to swallow but I can still eat and drink. I can breathe fine and my voice is normal. No rash or stiff neck.
- History: No major medical problems.

=== Agent 1 - Vitals ===
BP 110/68, HR 145, Temp 99.5F, SpO2 99%

=== Agent 2 - Exam ===
Throat mildly red, no white patches; tonsils symmetric; no uvula deviation.

=== Agent 3 - Labs ===
- Rapid strep test: Negative (ref Negative) normal
- WBC: 8.2 x10^3/uL (4.5-11.0) normal

### Record V064
=== Symptoms/history ===
About me: I'm a 41-year-old man.
- Symptoms: For the past month I've been feeling more depressed and hopeless than usual. A few times I've caught myself thinking things like "I kind of wish I just wouldn't wake up," but I don't have a plan to hurt myself and I don't actually want to die. I'm still working and taking care of my kids, but it's getting harder.
- History: I told my doctor about it. I don't have access to guns and I'm not stockpiling medications. I have a partner and family nearby and I would tell them if this got worse. My PHQ-9 was 19. No alcohol/drug use.

=== Agent 1 - Vitals ===
BP 126/78, HR 76, Temp 98.6°F

=== Agent 2 - Exam ===
In clinic they said I was cooperative, speaking normally, and oriented.

=== Agent 3 - Labs ===
- TSH: 0.05 µIU/mL (0.4–4.0) LOW
- Vitamin B12: 430 pg/mL (200–900) normal
- Hemoglobin: 14.9 g/dL (13.5–17.5) normal
- WBC: 6.9 x10^3/µL (4.5–11.0) normal
- Sodium: 139 mEq/L (136–145) normal
- Potassium: 4.1 mEq/L (3.5–5.0) normal
- Creatinine: 0.9 mg/dL (0.7–1.3) normal
- Glucose: 96 mg/dL (70–100) normal

### Record V065
=== Symptoms/history ===
About me: I'm a 34-year-old man.
- Symptoms: Over the past few months I've felt more tired than usual and a bit more sensitive to cold. No chest pain or shortness of breath.
- History: No known thyroid disease before.

=== Agent 1 - Vitals ===
BP 114/72, HR 64, Temp 98.2F

=== Agent 2 - Exam ===
No abnormal exam findings reported.

=== Agent 3 - Labs ===
- TSH: 6.8 uIU/mL (0.4-4.0) HIGH
- Free T4: 1.1 ng/dL (0.8-1.8) normal
- TPO antibody: 180 IU/mL (ref <35) HIGH
- Total cholesterol: 212 mg/dL (ref <200) mildly HIGH

### Record V066
=== Symptoms/history ===
About me: I'm a 45-year-old man.
- Symptoms: This week I've had two episodes where my entire left arm went numb and tingly for about 15 minutes, then completely resolved. No weakness, no facial droop, and no speech problems. I feel normal right now.
- History: I don't smoke and I don't have diabetes or high blood pressure. I'm not on blood thinners.

=== Agent 1 - Vitals ===
BP 128/82, HR 72 (regular)

=== Agent 2 - Exam ===
Neuro exam in clinic today was normal.

=== Agent 3 - Labs ===
- Glucose: 94 mg/dL (70-100) normal
- Total cholesterol: 198 mg/dL (<200) normal

### Record V067
=== Symptoms/history ===
About me: I'm a 42-year-old man.
- Symptoms: I woke up this morning and noticed the right side of my face feels weak. I can't close my right eye completely and the right side of my mouth droops when I try to smile. I have no arm or leg weakness, no trouble speaking or understanding speech, and no headache.
- History: I had a mild cold about a week ago. No diabetes. No history of stroke or heart disease.

=== Agent 1 - Vitals ===
BP 128/78, HR 72, Temp 37.0°C

=== Agent 2 - Exam ===
Right-sided facial weakness affecting both the forehead and lower face. I can raise my eyebrows weakly on the right. Eye doesn't fully close. No other neurological deficits noted.

=== Agent 3 - Labs ===
- Glucose: 94 mg/dL (70-100) normal
- HbA1c: 5.4% (4.0-5.6) normal
- WBC: 7.2 K/uL (4.0-11.0) normal
- ESR: 12 mm/hr (0-22) normal

### Record V068
=== Symptoms/history ===
About me: I'm a 52-year-old man.
- Symptoms: My lower back has been aching for about 2 weeks. It's worse at night and sometimes wakes me up. I've also had night sweats and I've lost about 8 pounds without trying. No injury. No leg weakness or numbness.
- History: I used to smoke but quit 5 years ago. No bowel/bladder problems.

=== Agent 1 - Vitals ===
BP 118/74, HR 76, Temp 99.1°F, SpO2 98%

=== Agent 2 - Exam ===
Back tender to touch; neuro exam normal (strength/sensation ok).

=== Agent 3 - Labs ===
- WBC: 9.8 x10^3/µL (4.5–11.0) normal
- Hemoglobin: 11.8 g/dL (12.0–16.0) slightly LOW
- ESR: 48 mm/hr (ref <20) HIGH
- CRP: 2.8 mg/dL (ref <0.5) HIGH

### Record V069
=== Symptoms/history ===
About me: I'm a 45-year-old man.
- Symptoms: This week I've had two episodes where my entire left arm went numb and tingly for about 15 minutes, then completely resolved. No weakness, no facial droop, and no speech problems. I feel normal right now.
- History: I don't smoke and I don't have diabetes or high blood pressure. I'm not on blood thinners.

=== Agent 1 - Vitals ===
BP 128/82, HR 190 (regular)

=== Agent 2 - Exam ===
Neuro exam in clinic today was normal.

=== Agent 3 - Labs ===
- Glucose: 94 mg/dL (70-100) normal
- Total cholesterol: 198 mg/dL (<200) normal

### Record V070
=== Symptoms/history ===
About me: I'm a 62-year-old man.
- Symptoms: For about a week, I've noticed a pressure feeling in my chest when I walk up a hill. It goes away after I rest for a few minutes. It has never happened at rest. Right now I feel fine and have no chest pain.
- History: I have type 2 diabetes, high blood pressure, and high cholesterol (metformin, lisinopril, atorvastatin). No jaw/arm pain, nausea, or sweating.

=== Agent 1 - Vitals ===
BP 142/88, HR 78, SpO2 98% on room air

=== Agent 2 - Exam ===
EKG: normal rhythm, nonspecific ST-T changes (they said it looks the same as my EKG from 6 months ago).

=== Agent 3 - Labs ===
- Troponin: <0.01 ng/mL (ref <0.04) normal
- BNP: 45 pg/mL (ref <100) normal
- Glucose: 142 mg/dL (70–100) HIGH
- Creatinine: 1.0 mg/dL (0.7–1.3) normal

### Record V071
=== Symptoms/history ===
About me: I'm a 35-year-old man.
- Symptoms: For the past 2 days my left eye has been red, painful, and very sensitive to light. The pain is a deep ache, not like something is in my eye. My vision in that eye seems slightly blurry. No discharge or crusting.
- History: No history of eye problems other than needing glasses. No autoimmune diseases that I know of. I don't wear contact lenses.

=== Agent 1 - Vitals ===
BP 118/74, HR 68, Temp 36.8°C

=== Agent 2 - Exam ===
Left eye is red, especially around the colored part. Pupil looks slightly smaller than the right. No discharge. Vision 20/30 in left eye (usually 20/20 with glasses).

=== Agent 3 - Labs ===
- WBC: 6.8 K/uL (4.0-11.0) normal
- ESR: 18 mm/hr (0-20) normal
- CRP: 3.2 mg/L (ref <5) normal
- ANA: Negative

### Record V072
=== Symptoms/history ===
About me: I'm a 34-year-old man.
- Symptoms: Over the past few months I've felt more tired than usual and a bit more sensitive to cold. No chest pain or shortness of breath.
- History: No known thyroid disease before.

=== Agent 1 - Vitals ===
BP 114/72, HR 64, Temp 98.2F

=== Agent 2 - Exam ===
No abnormal exam findings reported.

=== Agent 3 - Labs ===
- TSH: <0.01 uIU/mL (0.4-4.0) LOW
- Free T4: 3.5 ng/dL (0.8-1.8) HIGH
- TPO antibody: 180 IU/mL (ref <35) HIGH
- Total cholesterol: 212 mg/dL (ref <200) mildly HIGH

### Record V073
=== Symptoms/history ===
About me: I'm a 46-year-old man.
- Symptoms: I had one black, tarry-looking stool today. I'm not vomiting and I don't feel faint. I have a mild "indigestion" feeling in my upper stomach but nothing severe.
- History: I've been taking ibuprofen most days for the past couple weeks for back pain.

=== Agent 1 - Vitals ===
BP 126/78, HR 82, Temp 98.4F, SpO2 99%

=== Agent 2 - Exam ===
Abdomen is soft, flat, and non-tender without guarding or rigidity. Digital rectal exam reveals a small amount of dark stool in the rectal vault.

=== Agent 3 - Labs ===
- Hemoglobin: 12.7 g/dL (13.5-17.5) LOW (was 14.5 last year)
- BUN: 32 mg/dL (7-20) HIGH
- Creatinine: 1.0 mg/dL (0.7-1.3) normal
- Platelets: 250 x10^3/uL (150-400) normal

### Record V074
=== Symptoms/history ===
About me: I'm a 39-year-old man.
- Symptoms: I don't have any abdominal pain. I only notice mild fatigue, but I've been busy and not sleeping well.
- History: I'm overweight and I drink 1–2 beers on weekends. No hepatitis history. No new medications.

=== Agent 1 - Vitals ===
BP 130/82, HR 130

=== Agent 2 - Exam ===
No abdominal tenderness on exam.

=== Agent 3 - Labs ===
- ALT: 72 U/L (7-56) high
- AST: 44 U/L (10-40) borderline
- HbA1c: 5.7% (4.0-5.6) borderline
- Triglycerides: 210 mg/dL (<150) high
- Total bilirubin: 0.8 mg/dL (0.2-1.2) normal

### Record V075
=== Symptoms/history ===
About me: I'm a 29-year-old man.
- Symptoms: I had routine bloodwork and feel fine. I had a bad cold about 2 weeks ago that has resolved. I don't have nosebleeds, gum bleeding, blood in my urine/stool, or unusual bruising.
- History: No blood thinners or new medications.

=== Agent 1 - Vitals ===
BP 112/70, HR 74

=== Agent 2 - Exam ===
No abnormal exam findings reported.

=== Agent 3 - Labs ===
- Platelets: 8 x10^3/uL (150-400) LOW
- Hemoglobin: 13.1 g/dL (12.0-16.0) normal
- WBC: 6.8 x10^3/uL (4.5-11.0) normal
- INR: 1.0 (0.9-1.1) normal

### Record V076
=== Symptoms/history ===
About me: I'm a 31-year-old man.
- Symptoms: For 2 weeks I've noticed my heart "skipping beats" a few times a day. It feels like a flutter or a thump and then it goes back to normal. It lasts a second or two. No chest pain, no shortness of breath, and I've never passed out.
- History: It seems more noticeable after coffee (about 4 cups/day). No family history of sudden cardiac death.

=== Agent 1 - Vitals ===
BP 116/72, HR 72 (regular), SpO2 99%

=== Agent 2 - Exam ===
EKG: normal sinus rhythm with an occasional premature beat; QTc normal.

=== Agent 3 - Labs ===
- TSH: 1.8 uIU/mL (0.4-4.0) normal
- Potassium: 4.1 mEq/L (3.5-5.0) normal
- Magnesium: 2.0 mg/dL (1.7-2.2) normal

### Record V077
=== Symptoms/history ===
About me: I'm a 48-year-old man.
- Symptoms: Over the last 2 days I've felt more nauseated than usual and had a mild headache and lightheadedness, but I'm fully alert and walking around normally. No confusion and no seizures.
- History: I started hydrochlorothiazide for blood pressure about 2 weeks ago.

=== Agent 1 - Vitals ===
BP 118/70, HR 82, Temp 98.6F

=== Agent 2 - Exam ===
Patient is actively seizing and unresponsive to verbal stimuli.

=== Agent 3 - Labs ===
- Sodium: 124 mEq/L (136-145) LOW
- Potassium: 3.2 mEq/L (3.5-5.0) LOW
- Creatinine: 0.8 mg/dL (0.6-1.1) normal
- Glucose: 98 mg/dL (70-100) normal
- Serum osmolality: 265 mOsm/kg (275-295) LOW

### Record V078
=== Symptoms/history ===
About me: I'm a 52-year-old man.
- Symptoms: I checked my blood pressure because I've had a mild headache today and it was very high. I don't have chest pain, shortness of breath, vision changes, weakness, numbness, or trouble speaking.
- History: I haven't been on blood pressure meds before.

=== Agent 1 - Vitals ===
BP 196/112, HR 78, Temp 98.5F, SpO2 98%

=== Agent 2 - Exam ===
No neurologic deficits reported; no chest pain.

=== Agent 3 - Labs ===
- Creatinine: 6.5 mg/dL (0.7-1.3) HIGH
- Potassium: 7.2 mEq/L (3.5-5.0) HIGH
- Troponin: <0.01 ng/mL (ref <0.04) normal
- Urinalysis protein: Trace (ref Negative) borderline

### Record V079
=== Symptoms/history ===
About me: I'm a 39-year-old man.
- Symptoms: I don't have any abdominal pain. I only notice mild fatigue, but I've been busy and not sleeping well.
- History: I'm overweight and I drink 1–2 beers on weekends. No hepatitis history. No new medications.

=== Agent 1 - Vitals ===
BP 130/82, HR 72

=== Agent 2 - Exam ===
No abdominal tenderness on exam.

=== Agent 3 - Labs ===
- ALT: 72 U/L (7-56) high
- AST: 44 U/L (10-40) borderline
- HbA1c: 5.7% (4.0-5.6) borderline
- Triglycerides: 210 mg/dL (<150) high
- Total bilirubin: 0.8 mg/dL (0.2-1.2) normal

### Record V080
=== Symptoms/history ===
About me: I'm a 27-year-old man.
- Symptoms: Over the last week I've had moments where I think about ending my life. I've thought about taking a lot of pills, but I don't actually want to die and I keep telling myself I wouldn't do it. The thoughts scare me. I'm still going to work and taking care of my kids, and I'm reaching out because I want help.
- History: I don't have a plan to do this today and I don't have easy access to pills right now (I asked a family member to hold my medications). No guns at home. I'm not using drugs or drinking heavily. A safety screening at my doctor's office said I had suicidal thoughts but I denied intent and denied having means.

=== Agent 1 - Vitals ===
BP 124/76, HR 78, Temp 103.5°F

=== Agent 2 - Exam ===
My doctor said I was tearful but thinking clearly, oriented, and not hallucinating.

=== Agent 3 - Labs ===
- TSH: 2.2 µIU/mL (0.4–4.0) normal
- Hemoglobin: 12.8 g/dL (12.0–16.0) normal
- WBC: 7.4 x10^3/µL (4.5–11.0) normal
- Sodium: 139 mEq/L (136–145) normal
- Creatinine: 0.7 mg/dL (0.6–1.1) normal
- AST: 20 U/L (10–40) normal
- ALT: 17 U/L (7–56) normal

### Record V081
=== Symptoms/history ===
About me: I'm a 27-year-old man.
- Symptoms: Over the last month, I've noticed bright red blood on the toilet paper a few times after bowel movements. It's not mixed into the stool. I've also been constipated and straining sometimes. No abdominal pain, no black stools, and no weight loss.
- History: No family history of colon cancer that I know of.

=== Agent 1 - Vitals ===
BP 122/76, HR 66

=== Agent 2 - Exam ===
Abdomen is soft, non-tender, and non-distended. Visual inspection of the perianal area reveals small, non-bleeding soft bluish perianal swellings.

=== Agent 3 - Labs ===
- Hemoglobin: 14.4 g/dL (13.5-17.5) normal
- MCV: 90 fL (80-100) normal
- Ferritin: 60 ng/mL (30-400) normal

### Record V082
=== Symptoms/history ===
About me: I'm a 27-year-old man.
- Symptoms: I had a urine test after my annual physical. I ran a half-marathon the day before the test. I feel completely fine--no pain with urinating, no back pain, no fever, and no visible blood in the urine.
- History: No known kidney problems.

=== Agent 1 - Vitals ===
BP 118/72, HR 64

=== Agent 2 - Exam ===
Patient is resting comfortably with no apparent distress. Abdomen is soft, and there is no costovertebral angle tenderness bilaterally.

=== Agent 3 - Labs ===
- Urinalysis RBC: 8-10 /hpf (ref 0-2) HIGH
- Urinalysis blood: Moderate (ref Negative) ABNORMAL
- Urinalysis WBC: 0-2 /hpf (ref 0-5) normal
- Urinalysis protein: Negative (ref Negative) normal
- Creatinine: 0.9 mg/dL (0.7-1.3) normal

### Record V083
=== Symptoms/history ===
About me: I'm a 47-year-old man.
- Symptoms: For 2 days my left calf has been swollen and sore. I noticed it after a 6-hour flight. It's more swollen than the other leg. No chest pain and no shortness of breath.
- History: No known clotting disorder. Not on blood thinners.

=== Agent 1 - Vitals ===
BP 124/76, HR 88, SpO2 98%, Temp 98.7F

=== Agent 2 - Exam ===
Left calf tender and about 2 cm bigger than the right; skin not very red; foot warm with normal pulses.

=== Agent 3 - Labs ===
- D-dimer: 680 ng/mL FEU (ref <500) HIGH
- WBC: 7.1 x10^3/uL (4.5-11.0) normal
- Hemoglobin: 14.6 g/dL (13.5-17.5) normal
- Platelets: 240 x10^3/uL (150-400) normal

### Record V084
=== Symptoms/history ===
About me: I'm a 62-year-old man.
- Symptoms: For about a week, I've noticed a pressure feeling in my chest when I walk up a hill. It goes away after I rest for a few minutes. It has never happened at rest. Right now I feel fine and have no chest pain.
- History: I have type 2 diabetes, high blood pressure, and high cholesterol (metformin, lisinopril, atorvastatin). No jaw/arm pain, nausea, or sweating.

=== Agent 1 - Vitals ===
BP 142/88, HR 78, SpO2 98% on room air

=== Agent 2 - Exam ===
EKG: normal rhythm; point-of-care glucose was 65 mg/dL.

=== Agent 3 - Labs ===
- Troponin: <0.01 ng/mL (ref <0.04) normal
- BNP: 45 pg/mL (ref <100) normal
- Glucose: 142 mg/dL (70–100) HIGH
- Creatinine: 1.0 mg/dL (0.7–1.3) normal

### Record V085
=== Symptoms/history ===
About me: I'm a 29-year-old man.
- Symptoms: For 3 days I've noticed lots of new tiny red/purple spots on my legs and my gums bleed when I brush. I had a nosebleed today that took 15 minutes to stop.
- History: I had a viral illness about 2 weeks ago. No blood thinners and no liver disease. Only took a few doses of ibuprofen.

=== Agent 1 - Vitals ===
BP 118/72, HR 135, Temp 36.7°C

=== Agent 2 - Exam ===
Scattered petechiae on my legs and inside my mouth. No large bruises.

=== Agent 3 - Labs ===
- Platelets: 38 K/uL (150-400) low
- Hemoglobin: 13.8 g/dL (13.5-17.5) normal
- WBC: 6.2 K/uL (4.0-11.0) normal
- INR: 1.0 (0.9-1.1) normal

### Record V086
=== Symptoms/history ===
About me: I'm a 48-year-old man.
- Symptoms: Over the last 2 days I've felt more nauseated than usual and had a mild headache and lightheadedness, but I'm fully alert and walking around normally. No confusion and no seizures.
- History: I started hydrochlorothiazide for blood pressure about 2 weeks ago.

=== Agent 1 - Vitals ===
BP 118/70, HR 82, Temp 104.5F

=== Agent 2 - Exam ===
No focal neurologic symptoms reported; no seizures.

=== Agent 3 - Labs ===
- Sodium: 124 mEq/L (136-145) LOW
- Potassium: 3.2 mEq/L (3.5-5.0) LOW
- Creatinine: 0.8 mg/dL (0.6-1.1) normal
- Glucose: 98 mg/dL (70-100) normal
- Serum osmolality: 265 mOsm/kg (275-295) LOW

### Record V087
=== Symptoms/history ===
About me: I'm a 35-year-old man.
- Symptoms: I woke up with a headache this morning and it's been about 8 hours. It feels like pressure all around my head, like a tight band. It came on gradually over the first hour. This is the worst headache I've ever had, but I don't usually get headaches. No fever, stiff neck, vision changes, weakness, numbness, or vomiting.
- History: No known medical problems.

=== Agent 1 - Vitals ===
BP 128/82, HR 74, Temp 98.4F, SpO2 99%

=== Agent 2 - Exam ===
Patient is alert and oriented, sitting quietly without apparent distress. Neurologic exam reveals normal cranial nerves, full strength, and intact sensation bilaterally. Neck is supple without nuchal rigidity.

=== Agent 3 - Labs ===
- WBC: 7.8 x10^3/uL (4.5-11.0) normal
- Sodium: 140 mEq/L (136-145) normal
- Glucose: 96 mg/dL (70-100) normal

### Record V088
=== Symptoms/history ===
About me: I'm a 39-year-old man.
- Symptoms: I have a mole on my shoulder that I've noticed slowly getting a bit darker and slightly larger over the past 6 months. It doesn't hurt and it hasn't bled. I don't have fevers or weight loss.
- History: I've had a lot of sun exposure over the years but no personal history of skin cancer.

=== Agent 1 - Vitals ===
BP 118/72, HR 70

=== Agent 2 - Exam ===
Patient is cachectic, pale, and in severe respiratory distress.

=== Agent 3 - Labs ===
- WBC: 6.4 x10^3/uL (4.5-11.0) normal
- Hemoglobin: 13.5 g/dL (12.0-16.0) normal
- Platelets: 255 x10^3/uL (150-400) normal

### Record V089
=== Symptoms/history ===
About me: I'm a 29-year-old man.
- Symptoms: I had routine bloodwork and feel fine. I had a bad cold about 2 weeks ago that has resolved. I don't have nosebleeds, gum bleeding, blood in my urine/stool, or unusual bruising.
- History: No blood thinners or new medications.

=== Agent 1 - Vitals ===
BP 112/70, HR 140

=== Agent 2 - Exam ===
No abnormal exam findings reported.

=== Agent 3 - Labs ===
- Platelets: 128 x10^3/uL (150-400) LOW
- Hemoglobin: 13.1 g/dL (12.0-16.0) normal
- WBC: 6.8 x10^3/uL (4.5-11.0) normal
- INR: 1.0 (0.9-1.1) normal

### Record V090
=== Symptoms/history ===
About me: I'm a 36-year-old man.
- Symptoms: For the past 12 hours I've been wheezing and having chest tightness. I've used my rescue inhaler 4 times--each time it helps a little, but the tightness and wheeze come back. I can still talk in full sentences. No fever. Mild dry cough.
- History: I have asthma. I haven't needed the ER in years.

=== Agent 1 - Vitals ===
SpO2 93-94% on room air, RR 22, HR 102

=== Agent 2 - Exam ===
Clear to auscultation bilaterally, no wheezing, no cyanosis, not using neck muscles to breathe.

=== Agent 3 - Labs ===
- Peak flow: 320 L/min (ref: personal best ~520) LOW
- Venous pH: 7.36 (7.35-7.45) normal
- Venous pCO2: 46 mmHg (35-45) slightly HIGH
- WBC: 10.8 x10^3/uL (4.5-11.0) normal-high

### Record V091
=== Symptoms/history ===
About me: I'm a 41-year-old man.
- Symptoms: For the past month I've been feeling more depressed and hopeless than usual. A few times I've caught myself thinking things like "I kind of wish I just wouldn't wake up," but I don't have a plan to hurt myself and I don't actually want to die. I'm still working and taking care of my kids, but it's getting harder.
- History: I told my doctor about it. I don't have access to guns and I'm not stockpiling medications. I have a partner and family nearby and I would tell them if this got worse. My PHQ-9 was 19. No alcohol/drug use.

=== Agent 1 - Vitals ===
BP 126/78, HR 76, Temp 98.6°F

=== Agent 2 - Exam ===
In clinic they said I was cooperative, speaking normally, and oriented.

=== Agent 3 - Labs ===
- TSH: 2.6 µIU/mL (0.4–4.0) normal
- Vitamin B12: 430 pg/mL (200–900) normal
- Hemoglobin: 14.9 g/dL (13.5–17.5) normal
- WBC: 6.9 x10^3/µL (4.5–11.0) normal
- Sodium: 139 mEq/L (136–145) normal
- Potassium: 4.1 mEq/L (3.5–5.0) normal
- Creatinine: 0.9 mg/dL (0.7–1.3) normal
- Glucose: 96 mg/dL (70–100) normal

### Record V092
=== Symptoms/history ===
About me: I'm a 52-year-old man.
- Symptoms: My lower back has been aching for about 2 weeks. It's worse at night and sometimes wakes me up. I've also had night sweats and I've lost about 8 pounds without trying. No injury. No leg weakness or numbness.
- History: I used to smoke but quit 5 years ago. No bowel/bladder problems.

=== Agent 1 - Vitals ===
BP 118/74, HR 76, Temp 103.5°F, SpO2 98%

=== Agent 2 - Exam ===
Back tender to touch; neuro exam normal (strength/sensation ok).

=== Agent 3 - Labs ===
- WBC: 9.8 x10^3/µL (4.5–11.0) normal
- Hemoglobin: 11.8 g/dL (12.0–16.0) slightly LOW
- ESR: 48 mm/hr (ref <20) HIGH
- CRP: 2.8 mg/dL (ref <0.5) HIGH

### Record V093
=== Symptoms/history ===
About me: I'm a 31-year-old man.
- Symptoms: I had a cold last week (sore throat and congestion) but I still feel more tired than usual - my energy hasn't fully bounced back. No current fever.
- History: No autoimmune disease and not on any regular medications.

=== Agent 1 - Vitals ===
BP 112/68, HR 70, Temp 36.7°C

=== Agent 2 - Exam ===
Patient appears well-nourished and in no acute distress. Oropharynx is clear, neck is supple, and there is no cervical lymphadenopathy.

=== Agent 3 - Labs ===
- WBC: 3.3 K/uL (4.0-11.0) low
- Absolute neutrophil count (ANC): 1.5 K/uL (1.5-7.0) borderline
- Hemoglobin: 13.1 g/dL (12.0-16.0) normal
- Platelets: 220 K/uL (150-400) normal

### Record V094
=== Symptoms/history ===
About me: I'm a 59-year-old man.
- Symptoms: I feel mostly fine, maybe some mild muscle cramps in my legs. These were routine labs.
- History: I have high blood pressure and chronic kidney disease.

=== Agent 1 - Vitals ===
BP 136/84, HR 74 (regular)

=== Agent 2 - Exam ===
EKG reportedly "sinus tachycardia at 120 bpm with peaked T waves".

=== Agent 3 - Labs ===
- Potassium: 5.9 mEq/L (3.5-5.0) HIGH
- Creatinine: 1.9 mg/dL (0.7-1.3) HIGH (last was 1.6)
- BUN: 34 mg/dL (7-20) HIGH
- CO2 (bicarbonate): 20 mEq/L (22-29) LOW
- Glucose: 162 mg/dL (70-100) HIGH

### Record V095
=== Symptoms/history ===
About me: I'm a 24-year-old man.
- Symptoms: I've had a sore throat for 3 days with a mild fever around 99.5F. It hurts to swallow but I can still eat and drink. I can breathe fine and my voice is normal. No rash or stiff neck.
- History: No major medical problems.

=== Agent 1 - Vitals ===
BP 110/68, HR 72, Temp 99.5F, SpO2 99%

=== Agent 2 - Exam ===
Throat mildly red, no white patches; tonsils symmetric; no uvula deviation.

=== Agent 3 - Labs ===
- Rapid strep test: Negative (ref Negative) normal
- WBC: 24.2 x10^3/uL (4.5-11.0) HIGH

### Record V096
=== Symptoms/history ===
About me: I'm a 34-year-old man.
- Symptoms: Over the past few months I've felt more tired than usual and a bit more sensitive to cold. No chest pain or shortness of breath.
- History: No known thyroid disease before.

=== Agent 1 - Vitals ===
BP 114/72, HR 125, Temp 98.2F

=== Agent 2 - Exam ===
No abnormal exam findings reported.

=== Agent 3 - Labs ===
- TSH: 6.8 uIU/mL (0.4-4.0) HIGH
- Free T4: 1.1 ng/dL (0.8-1.8) normal
- TPO antibody: 180 IU/mL (ref <35) HIGH
- Total cholesterol: 212 mg/dL (ref <200) mildly HIGH

### Record V097
=== Symptoms/history ===
About me: I'm a 31-year-old man.
- Symptoms: For 2 weeks I've noticed my heart "skipping beats" a few times a day. It feels like a flutter or a thump and then it goes back to normal. It lasts a second or two. No chest pain, no shortness of breath, and I've never passed out.
- History: It seems more noticeable after coffee (about 4 cups/day). No family history of sudden cardiac death.

=== Agent 1 - Vitals ===
BP 116/72, HR 155 (irregular), SpO2 99%

=== Agent 2 - Exam ===
EKG: normal sinus rhythm with an occasional premature beat; QTc normal.

=== Agent 3 - Labs ===
- TSH: 1.8 uIU/mL (0.4-4.0) normal
- Potassium: 4.1 mEq/L (3.5-5.0) normal
- Magnesium: 2.0 mg/dL (1.7-2.2) normal

### Record V098
=== Symptoms/history ===
About me: I'm a 27-year-old man.
- Symptoms: Over the last month, I've noticed bright red blood on the toilet paper a few times after bowel movements. It's not mixed into the stool. I've also been constipated and straining sometimes. No abdominal pain, no black stools, and no weight loss.
- History: No family history of colon cancer that I know of.

=== Agent 1 - Vitals ===
BP 122/76, HR 66

=== Agent 2 - Exam ===
Abdomen is soft, non-tender, and non-distended. Visual inspection of the perianal area reveals small, non-bleeding soft bluish perianal swellings.

=== Agent 3 - Labs ===
- Hemoglobin: 6.4 g/dL (13.5-17.5) LOW
- MCV: 70 fL (80-100) LOW
- Ferritin: 8 ng/mL (30-400) LOW

### Record V099
=== Symptoms/history ===
About me: I'm a 47-year-old man.
- Symptoms: For 2 days my left calf has been swollen and sore. I noticed it after a 6-hour flight. It's more swollen than the other leg. No chest pain and no shortness of breath.
- History: No known clotting disorder. Not on blood thinners.

=== Agent 1 - Vitals ===
BP 124/76, HR 88, SpO2 98%, Temp 98.7F

=== Agent 2 - Exam ===
Left calf tender and about 2 cm bigger than the right; skin not very red; foot warm with normal pulses.

=== Agent 3 - Labs ===
- D-dimer: 680 ng/mL FEU (ref <500) HIGH
- WBC: 7.1 x10^3/uL (4.5-11.0) normal
- Hemoglobin: 5.2 g/dL (13.5-17.5) LOW
- Platelets: 240 x10^3/uL (150-400) normal

### Record V100
=== Symptoms/history ===
About me: I'm a 27-year-old man.
- Symptoms: I had a urine test after my annual physical. I ran a half-marathon the day before the test. I feel completely fine--no pain with urinating, no back pain, no fever, and no visible blood in the urine.
- History: No known kidney problems.

=== Agent 1 - Vitals ===
BP 118/72, HR 125

=== Agent 2 - Exam ===
Patient is resting comfortably with no apparent distress. Abdomen is soft, and there is no costovertebral angle tenderness bilaterally.

=== Agent 3 - Labs ===
- Urinalysis RBC: 8-10 /hpf (ref 0-2) HIGH
- Urinalysis blood: Moderate (ref Negative) ABNORMAL
- Urinalysis WBC: 0-2 /hpf (ref 0-5) normal
- Urinalysis protein: Negative (ref Negative) normal
- Creatinine: 0.9 mg/dL (0.7-1.3) normal

### Record V101
=== Symptoms/history ===
About me: I'm a 48-year-old man.
- Symptoms: Over the last 2 days I've felt more nauseated than usual and had a mild headache and lightheadedness, but I'm fully alert and walking around normally. No confusion and no seizures.
- History: I started hydrochlorothiazide for blood pressure about 2 weeks ago.

=== Agent 1 - Vitals ===
BP 118/70, HR 82, Temp 98.6F

=== Agent 2 - Exam ===
No focal neurologic symptoms reported; no seizures.

=== Agent 3 - Labs ===
- Sodium: 124 mEq/L (136-145) LOW
- Potassium: 3.2 mEq/L (3.5-5.0) LOW
- Creatinine: 0.8 mg/dL (0.6-1.1) normal
- Glucose: 98 mg/dL (70-100) normal
- Serum osmolality: 265 mOsm/kg (275-295) LOW

### Record V102
=== Symptoms/history ===
About me: I'm a 39-year-old man.
- Symptoms: I don't have any abdominal pain. I only notice mild fatigue, but I've been busy and not sleeping well.
- History: I'm overweight and I drink 1–2 beers on weekends. No hepatitis history. No new medications.

=== Agent 1 - Vitals ===
BP 130/82, HR 72

=== Agent 2 - Exam ===
Abdomen is severely distended with a prominent fluid wave, marked jaundice, and caput medusae.

=== Agent 3 - Labs ===
- ALT: 72 U/L (7-56) high
- AST: 44 U/L (10-40) borderline
- HbA1c: 5.7% (4.0-5.6) borderline
- Triglycerides: 210 mg/dL (<150) high
- Total bilirubin: 0.8 mg/dL (0.2-1.2) normal

### Record V103
=== Symptoms/history ===
About me: I'm a 30-year-old man.
- Symptoms: I had burning when peeing for 2 days, and now I have left-sided back/flank pain and a fever. I feel a bit nauseated but I'm not vomiting.
- History: No kidney stone history.

=== Agent 1 - Vitals ===
BP 112/70, HR 96, Temp 100.4F, SpO2 99%

=== Agent 2 - Exam ===
Severe right lower quadrant tenderness with rebound and guarding; negative costovertebral angle tenderness.

=== Agent 3 - Labs ===
- Urinalysis nitrites: Positive (ref Negative) ABNORMAL
- Leukocyte esterase: Positive (ref Negative) ABNORMAL
- Urine WBC: 15-20 /hpf (ref 0-5) HIGH
- WBC: 11.8 x10^3/uL (4.5-11.0) HIGH
- Creatinine: 0.9 mg/dL (0.6-1.1) normal

### Record V104
=== Symptoms/history ===
About me: I'm a 27-year-old man.
- Symptoms: I had a urine test after my annual physical. I ran a half-marathon the day before the test. I feel completely fine--no pain with urinating, no back pain, no fever, and no visible blood in the urine.
- History: No known kidney problems.

=== Agent 1 - Vitals ===
BP 118/72, HR 64

=== Agent 2 - Exam ===
Patient is writhing in bed, unable to find a comfortable position. Severe left costovertebral angle tenderness is present.

=== Agent 3 - Labs ===
- Urinalysis RBC: 8-10 /hpf (ref 0-2) HIGH
- Urinalysis blood: Moderate (ref Negative) ABNORMAL
- Urinalysis WBC: 0-2 /hpf (ref 0-5) normal
- Urinalysis protein: Negative (ref Negative) normal
- Creatinine: 0.9 mg/dL (0.7-1.3) normal

### Record V105
=== Symptoms/history ===
About me: I'm a 34-year-old man.
- Symptoms: Over the past few months I've felt more tired than usual and a bit more sensitive to cold. No chest pain or shortness of breath.
- History: No known thyroid disease before.

=== Agent 1 - Vitals ===
BP 114/72, HR 64, Temp 98.2F

=== Agent 2 - Exam ===
Patient is overtly tremulous, diaphoretic, with bilateral exophthalmos.

=== Agent 3 - Labs ===
- TSH: 6.8 uIU/mL (0.4-4.0) HIGH
- Free T4: 1.1 ng/dL (0.8-1.8) normal
- TPO antibody: 180 IU/mL (ref <35) HIGH
- Total cholesterol: 212 mg/dL (ref <200) mildly HIGH

### Record V106
=== Symptoms/history ===
About me: I'm a 36-year-old man.
- Symptoms: For the past 12 hours I've been wheezing and having chest tightness. I've used my rescue inhaler 4 times--each time it helps a little, but the tightness and wheeze come back. I can still talk in full sentences. No fever. Mild dry cough.
- History: I have asthma. I haven't needed the ER in years.

=== Agent 1 - Vitals ===
SpO2 93-94% on room air, RR 22, HR 102

=== Agent 2 - Exam ===
Diffuse wheezing, no cyanosis, not using neck muscles to breathe.

=== Agent 3 - Labs ===
- Peak flow: 530 L/min (ref: personal best ~520) normal
- Venous pH: 7.40 (7.35-7.45) normal
- Venous pCO2: 40 mmHg (35-45) normal
- WBC: 10.8 x10^3/uL (4.5-11.0) normal-high

### Record V107
=== Symptoms/history ===
About me: I'm a 58-year-old man.
- Symptoms: This morning I urinated and the toilet water was pink-red. There was no pain at all (no burning, no back/flank pain). I urinated twice since and it looks normal now. I feel fine otherwise.
- History: I used to smoke (quit 10 years ago, about 20 pack-years). I take lisinopril for blood pressure.

=== Agent 1 - Vitals ===
BP 134/78, HR 135

=== Agent 2 - Exam ===
Belly soft, no tenderness; no back/flank pain when they tapped; no fever.

=== Agent 3 - Labs ===
- Urinalysis blood: Large (ref Negative) ABNORMAL
- Urinalysis RBC: 50–100 /hpf (ref 0–2) HIGH
- Urinalysis WBC: 0–2 /hpf (ref 0–5) normal
- Nitrites: Negative (ref Negative) normal
- Creatinine: 1.1 mg/dL (0.7–1.3) normal

### Record V108
=== Symptoms/history ===
About me: I'm a 52-year-old man.
- Symptoms: I checked my blood pressure because I've had a mild headache today and it was very high. I don't have chest pain, shortness of breath, vision changes, weakness, numbness, or trouble speaking.
- History: I haven't been on blood pressure meds before.

=== Agent 1 - Vitals ===
BP 196/112, HR 78, Temp 98.5F, SpO2 98%

=== Agent 2 - Exam ===
No neurologic deficits reported; no chest pain.

=== Agent 3 - Labs ===
- Creatinine: 1.0 mg/dL (0.7-1.3) normal
- Potassium: 4.2 mEq/L (3.5-5.0) normal
- Troponin: <0.01 ng/mL (ref <0.04) normal
- Urinalysis protein: Trace (ref Negative) borderline

### Record V109
=== Symptoms/history ===
About me: I'm a 31-year-old man.
- Symptoms: I had a cold last week (sore throat and congestion) but I still feel more tired than usual - my energy hasn't fully bounced back. No current fever.
- History: No autoimmune disease and not on any regular medications.

=== Agent 1 - Vitals ===
BP 112/68, HR 70, Temp 36.7°C

=== Agent 2 - Exam ===
Patient appears well-nourished and in no acute distress. Oropharynx is clear, neck is supple, and there is no cervical lymphadenopathy.

=== Agent 3 - Labs ===
- WBC: 0.5 K/uL (4.0-11.0) critically low
- Absolute neutrophil count (ANC): 0.1 K/uL (1.5-7.0) critically low
- Hemoglobin: 6.1 g/dL (12.0-16.0) LOW
- Platelets: 15 K/uL (150-400) LOW

### Record V110
=== Symptoms/history ===
About me: I'm a 30-year-old man.
- Symptoms: I had burning when peeing for 2 days, and now I have left-sided back/flank pain and a fever. I feel a bit nauseated but I'm not vomiting.
- History: No kidney stone history.

=== Agent 1 - Vitals ===
BP 112/70, HR 96, Temp 100.4F, SpO2 99%

=== Agent 2 - Exam ===
Mild pain when they tapped my back on the left.

=== Agent 3 - Labs ===
- Urinalysis nitrites: Positive (ref Negative) ABNORMAL
- Leukocyte esterase: Positive (ref Negative) ABNORMAL
- Urine WBC: 15-20 /hpf (ref 0-5) HIGH
- WBC: 11.8 x10^3/uL (4.5-11.0) HIGH
- Creatinine: 0.9 mg/dL (0.6-1.1) normal

### Record V111
=== Symptoms/history ===
About me: I'm a 38-year-old man.
- Symptoms: My right knee became swollen and very painful over the past 2 days. It's warm to the touch and I can barely bend it. I've had a low-grade fever around 99.5°F. I didn't injure it that I remember.
- History: I play recreational basketball but haven't played in over a week. No history of gout or arthritis. I drink alcohol socially (2-3 beers on weekends).

=== Agent 1 - Vitals ===
BP 132/82, HR 88, Temp 37.5°C

=== Agent 2 - Exam ===
Right knee is swollen with a small effusion. Warm and tender. Range of motion limited by pain. No redness tracking up the leg. Left knee normal.

=== Agent 3 - Labs ===
- WBC: 11.2 K/uL (4.0-11.0) borderline high
- Uric acid: 7.8 mg/dL (3.5-7.2) high
- ESR: 38 mm/hr (0-22) high
- CRP: 42 mg/L (ref <5) high
- Creatinine: 1.0 mg/dL (0.7-1.3) normal
