# SAAS: Resolving the Academic Consequence of an Absence

**A Case Study of a Student Absence and Academic Accommodation System**

UCUG1800 Technology & Innovation · HKUST(GZ) · December 2026

*Submitted individually, with the instructor's approval.*

---

**Argument in brief**

An absence is not a request but a set of academic consequences, and no existing system resolves them. SAAS is a working prototype that does: one submission, the affected assessments identified from the timetable, policy-driven routing, one of five resolutions per assessment, and an audit record. Its evidence is uneven, and the report says so. The technical claims rest on local testing with self-reported figures. The value claims are untested. What decides the outcome is whether an institution will give the Academic Registry (hereafter the Registry) ownership of the policy configuration. The recommendation is a bounded pilot in one high-conflict programme, with a stopping rule.

## 1. Development of the Innovation

The Individual Ideation stage in September 2026 already fixed the framing the final system keeps. An absence creates several academic decisions, and each one needs resolving. The unit of work is therefore the consequence, not the request. That document also fixed the three properties that survived unchanged: every affected assessment resolved explicitly, policy held as Registry-owned configuration rather than code, and privacy enforced structurally, so that an instructor receives the accommodation to apply and never the medical reason or the certificate.

Making the idea buildable was another matter. It specified nine leave categories, nine user roles and three routing cases. Two features were deferred: automated triage and certificate-authenticity checking. At the reliability then available, a wrong automated decision in a high-stakes academic process was not an acceptable risk. It closed by recommending that the work be narrowed to the assessment-conflict workflow.

Building the prototype was subtraction: an application of the innovation funnel. Each cut brought the design closer to the consequence. The nine categories became five, covering the cases that occur without requiring a taxonomy the Registry would have to maintain. The three routing cases collapsed into a two-stage rule: three days or fewer to the tutor as final decision; longer, or official and bereavement leave, to faculty review. This keeps the escalation logic and makes the two-tier form the pilot candidate. The prototype still retains a separate programme-office and Registry route for absences beyond seven days; simplifying that route is a proposal, not an implemented change. The deferred features stayed deferred, so the prototype contains no automated decision; what was added was the implementation described in Section 2.3 [11].

Three revisions followed the Week 13 presentation, each answering a question raised at it, and all three are revisions to the proposal rather than to the code, none of them yet implemented in the prototype: access rights were specified, the legal basis was re-anchored, and the competitive claim was narrowed (Section 6). Beyond these three, a fourth change belongs to the report itself: the evidentiary claim is now explicit. what is built is separated from what is inferred and from what is assumed. The recommendation narrowed accordingly, from a pilot to a pilot with preconditions and a stopping rule.

## 2. Problem and Final Innovation

### 2.1 The problem

The problem is not absence itself but the administrative residue it leaves. Take an illustrative case, not an observed one: a student with influenza misses three days across six courses. Under the current process that is six emails, six separate exchanges about the same medical certificate, and six decisions that nobody records in one place. No claim about frequency is made here; the case is used only to show the structure. When a student is absent, every assessment due in the affected period becomes a separate decision that someone must make and record. In the current process the student applies to each instructor separately — by email, by paper slip — as in the predecessor process described in [18] — or through a departmental system, depending on the institution — each instructor improvises a response, and no central record exists until a dispute forces one to be reconstructed. Four costs follow, and they fall on different parties. First, duplicated work across instructors. Second, inconsistent outcomes for comparable circumstances. Third, repeated disclosure of private medical reasons to parties who do not need them. Fourth, no audit trail when a decision is contested.

Published procedures at peer institutions exhibit the same fragmentation, and they exhibit it in writing. CUHK-Shenzhen requires the student to apply to the relevant teaching staff to make up the required work (8.1) and, beyond a week, to the Registry with a doctor-signed diagnosis and a study plan endorsed by the course teacher (8.2); its guidance then sends a non-PE absence to the instructor before the programme, a PE absence to the college before the PE teacher — the order inverted — and a long absence to the programme before the Registry [30]. Xinzhou Normal University sets five duration tiers with a different approver at each, and increases the number of copies of the paper slip that must be filed as the duration grows, reaching four separate copies at the fourth tier [31]. Dalian University of Foreign Languages requires the counsellor to sign first, the student then to carry the slip to each course teacher for signature, and the signed slip to be returned to the counsellor for filing [32]. Three institutions, three chains, and in each the unit of work is the leave record rather than the assessment it affects. The divergence is not a failure of implementation; it is what the written procedures specify.

HKUST(GZ)'s published Academic Registry guidance for **postgraduate** Leave from Study tiers approval by duration: one term is approved by the Thrust/Base, two consecutive terms by the Dean or the Dean's designee, and more than two are normally not considered, with health issues allowed in exceptional cases to start the period outside a term boundary [33]. This is a postgraduate rule and is used here as an analogy only; it does not describe undergraduate classroom absence or this course. The published procedures examined do not provide a rule for resolving one short absence across several course assessments. The gap is therefore not the absence of approval chains; it is the absence of an academic-consequence record.

The people who bear these costs are not the same people. Students bear the disclosure and the uncertainty, unevenly: a student with a recurring condition discloses repeatedly, and a student who writes less persuasive English or lacks a prior relationship with an instructor is differently placed to obtain a favourable outcome. An international student unfamiliar with informal email norms faces the same structural exposure. These are implications of the process, not observed cases. Instructors bear the negotiation time, small per case and large in aggregate. The Registry bears the institutional risk, because when a decision is contested there is no record of what was decided, on what basis, or by whom. The limitation is also a next step: the minimal validation proposed in Section 3.1 — five to eight student interviews and three instructor interviews — would measure the magnitude that published procedures cannot supply.

### 2.2 Why existing solutions do not resolve it

Each available tool addresses part of the process and none addresses the decision. Email carries the negotiation but has no routing, state or record. A form captures a request and does not resolve what follows it. A learning management system works at the level of the assignment, not the absence, and cannot represent one absence against six affected assessments. An enterprise messaging and approval platform routes an approval without modelling the consequence: it can record that a supervisor approved a request, not that six assessments were each resolved in a particular way.

Institutions have already invested in adjacent systems, and the pattern is consistent. Bristol's attendance monitoring is framed around student-visa compliance: it records contact points, and where a school uses the university app the student is responsible for recording attendance [13]. It directs a missed exam or assessment to a separate procedure [13]. That purpose differs from academic accommodation, and it is cited only to show that capture and consequence are handled separately. Manchester's SEAtS deployment likewise records attendance [12]. NTU's laboratory system digitalises attendance, absence notifications and make-up scheduling within one programme [14]; Hangzhou Dianzi University's platform adds intelligent leave requests and reports that its predecessor required students to carry a paper slip from teacher to teacher [18]; open-source projects such as appAbsence digitise the request itself [15], as does the serverless build described by Khan et al. [16]. All of these solve capture and, in some cases, approval within a bounded context. None models one absence against the assessments it affects across a student's whole timetable, and none produces an accommodation record that would survive a dispute.

The missing capability is therefore not workflow, which is a commodity, but an explicit model of the academic consequence of an absence, a policy layer that decides how each consequence is handled, and an audit layer that records the decision.

### 2.3 The final innovation

Two chains can be stated in a line each. Current: student to each instructor separately, six improvised responses, no central record. SAAS: one submission, the affected assessments identified from the timetable, policy routing, one resolution per assessment, an audit record [Tier A].

SAAS is a single web platform built around that model. A student selects one of five leave categories, enters dates, period and reason, and attaches evidence where the category requires it. The system previews the assessments affected by the absence from the timetable at half-day granularity, blocking overlapping ranges; the timetable itself is demonstration data until the SIS or LMS feed is connected. Each affected assessment is then routed by policy: three days or fewer to tutor approval as the final decision; longer absences, and official or bereavement leave, to faculty review; and absences beyond seven days additionally pass through the programme office and the Registry, reflecting the escalation rules in the prototype's documentation [11]. Sick leave requires an attachment, and a refusal requires a written reason. The instructor selects one of five resolutions per assessment: excused, make-up, alternative assessment, weight transfer, or refusal with reason. Every approval writes an audit record. The student sees status and comments in one place [11].

Three properties distinguish it from a better form. The unit of work is the consequence, so the system cannot record an approval that leaves the affected assessments unresolved. Privacy is structural rather than procedural: the instructor receives the accommodation to apply and never the medical reason or the certificate, so the sensitive information is not merely access-controlled but never enters that part of the workflow. And policy is configuration rather than code, owned by the Registry, so rules change without a release and institutional knowledge accumulates in a form the institution controls.

The version described here is narrower than the one presented in Week 13: it no longer claims that no comparable system exists, no longer implies measured savings, and presents its advantage as organisational rather than technical. What is unchanged is the central claim: current systems manage requests, and the unresolved object is the consequence.

## 3. Evidence and Course Concept Analysis

### 3.1 What the project actually knows

The evidence base is uneven, and saying so is more useful than presenting the innovation as validated. Three tiers are distinguishable.

Tier A, built and verified in local testing: the routing, resolution and audit behaviour of Section 2.3, plus atomic writes, optimistic concurrency and per-record PII audit, which records who viewed a specific request and when without copying the underlying personal data [11]. No campus deployment exists; the timetable is sample data and accounts are provisioned manually. Documentation at v1.20.0 records 302 unit tests (301 passing, one skipped locally) and 263 smoke checks, with tagged releases from v0.9.0 to v1.20.0 (self-reported) [11]. This describes the prototype's own behaviour; it says nothing about the capabilities of any host platform, which Section 6.3 leaves untested.

Tier B, inferred but unmeasured: that students experience the process as inconsistent, that instructors spend time negotiating each assessment, that the Registry carries dispute and audit cost, that standardisation improves equity, and that a university would pay for auditability.

Tier C, estimated without validation: adoption speed within a programme; a pilot cost of HK$30,000–80,000 and campus deployment of HK$500,000–1,500,000, which Section 4.3 sets against procurement awards supporting the order of magnitude only; that a pilot would produce measurable time savings. Untested capability claims, such as the host platform's routing capacity in Section 6.3, are listed separately rather than folded into Tier C.

No user research was conducted. The process description in Section 2 rests on published procedures [30]–[33], not on interviews, and the influenza case is explicitly illustrative. Section 2.1 uses [33] as a postgraduate-only analogy for duration-tiered approvals; it makes no claim about undergraduate classroom absence handling. What is undocumented is magnitude: how many assessments a typical absence touches, how long resolution takes, how often outcomes diverge. That is the largest limitation of the evidence base, and it is why the pilot in Section 7 treats even the problem statement as something to measure. Minimal validation is cheap: five to eight structured interviews with students who have requested an absence in the past year, and three with instructors, would convert Tier B to Tier A for those items.

Two consequences follow. The technical claims are the strongest part of the case and the value claims the weakest, and treating them as equally established would misrepresent the position. And Tier B is not a defect to conceal but the object of the pilot: each statement can be restated as a metric with a threshold: completeness of the decision trace, instructor hours per case, lead time. The pilot exists to move statements from B to A or discard them.

### 3.2 The incumbent design standardises forms, not decisions

In dominant-design terms, email-based absence management functions as the incumbent design [3][4][5]. The digitisation attempts are documented — attendance platforms, laboratory sign-in systems and leave-request applications all exist and are in use [13][14][15][16][18] — yet the manual chains persist alongside them, as the published procedures reviewed in Section 2.1 show [30]–[32]. Section 2.1 cites [33] only as a postgraduate analogy. The reason is not inertia. The incumbent standardises the *form* of a request while deliberately leaving the *decision* to individual discretion: an instructor receives an email and negotiates an outcome. Google Forms and LMS submission tools improve the form and leave the decision untouched [Tier B inference], which is why they have been absorbed rather than having displaced it.

A performance S-curve makes the same point in another register. The manual process of email, paper slip and signature is a mature technology on the flat part of its curve: reliable, widely understood and almost free at the margin, so further improvement to the form yields diminishing returns. That is why successive digitisation of the form has not displaced it; a better form is an increment on a curve that has already flattened. Encoding the decision rules is a different move. It does not improve the existing curve but starts another one, on which the unit of improvement is the consistency of a resolution rather than the speed of a submission.

A text schematic, qualitative rather than measured:
form quality          rises early, then flattens              [Tier B inference]
decision consistency  still near the foot of its curve      [Tier B inference]

The two curves are not the same curve redrawn. A form that is already good cannot yield much more; a decision process that is mostly unencoded has most of its improvement still ahead.

This relocates the competitive question. SAAS does not compete on form quality: a better form is a marginal improvement the incumbent can absorb. It competes on whether an institution wishes to standardise accommodation *decisions*, which is an administrative and political question, not a technical one. The resistance to expect is therefore not "your software does not work" but "our arrangement preserves judgement we are not ready to give up", and the decisive stakeholder is the Registry, not the IT department.

### 3.3 Complements, and who controls them

SAAS has almost no stand-alone value. It depends on four complements it does not own: a live timetable feed, an identity link through SSO, a notification channel, and a Registry willing to own the policy configuration [2][22]. The prototype consumes none of them [11].

Complement analysis locates the adoption problem precisely. IT allocates integration capacity against other systems, while the Registry owns the rules and is also the party whose discretionary authority is most reduced by encoding them. The actor who must supply the critical complement therefore has the strongest incentive to delay. And because the complements are institutional rather than purchased, the problem cannot be solved by spending money, only by securing a commitment before building further. That is why Registry ownership and integration feasibility are preconditions of the pilot, not tasks within it.

### 3.4 Tacit knowledge, spillovers, and the real risk

What distinguishes SAAS from a workflow tool is not its code, assembled from mature components, but the accommodation logic encoded in its configuration: which categories route to faculty review, how half-day boundaries are treated, when an exception is legitimate, what a refusal must state. That logic exists as tacit knowledge held by instructors and Registry staff, applied case by case and never written down [4].

Encoding it produces the only durable advantage [Tier B inference]. A competitor can reproduce the software in a semester [Tier C estimate]; it cannot reproduce a validated policy library, an accumulated case history, and the staff familiarity that makes the system authoritative. The switching cost accrues to institutional knowledge, not to technology. Applying the logic of spillovers [5], the flow here appears to run in one direction only: the inputs are commodity — cloud hosting, workflow engines and document storage are mature technologies borrowed from adjacent industries, and standard SSO and SIS integration patterns are widely documented — so the project benefits from spillovers it did nothing to create, while its outputs spill over far less because the policy configuration is specific to one Registry and one institution's rules. That asymmetry is an inference from the composition of the system rather than a measured finding, but it is simultaneously the argument for the moat and the argument against rapid diffusion.

The same mechanism carries the sharpest internal tension. Tacit knowledge is valuable partly because it is contextual: staff exercise judgement where no rule anticipates the case. Formalising it reduces that discretion, and a rule correct in most cases may be wrong precisely where discretion mattered. The innovation improves consistency at a cost to fitness for exceptions; that trade-off cannot be designed away, only bounded by preserving a documented exception route.

### 3.5 Diffusion: the chasm is institutional

On a diffusion S-curve, SAAS sits between innovators and early adopters [21]. A single-programme pilot is achievable now; a faculty requires the complements; the university requires the policy configuration to be recognised as infrastructure rather than one programme's local arrangement. That gap is the chasm, and it is institutional — no further software closes it. The beachhead must therefore be chosen for conflict intensity, not convenience: assessment-intensive programmes with large cohorts generate the most parallel decisions per absence and fail most visibly.

### 3.6 Timing: an early follower, not a first mover

The project is not a first mover. Email is the incumbent, commercial attendance systems exist, and LMS vendors could add accommodation workflow as a feature; the claim that no existing solution focuses explicitly on accommodation-decision workflows is a statement about search, not about the market.

The defensible position is early follower with a narrow beachhead [1][2][21]. In institutional software the advantage accrues to whoever secures the policy-ownership relationship, not to whoever ships first; a first mover without Registry ownership would build a system nobody configures. But waiting for complements forfeits learning that only a live pilot produces, and complements are unlikely to be built for an undemonstrated system. Entering narrowly and scaling on evidence dominates both premature scale-up and indefinite delay.

Three factors condition that timing. This is a Tier B inference drawn from the innovation-strategy framework in [4] and the course treatment in [5], not a measured finding. Switching costs favour the incumbent: email, LMS submission and existing student records are already embedded, so a new workflow must justify displacement rather than merely offer a better form. Learning curves favour a narrow pilot: Registry staff need time to configure policy rules, and the pilot programme carries that cost so later ones do not. Network effects favour the buyer-side relationship rather than raw user count [22]: each additional programme that configures the policy layer makes the audit record more useful to the Registry and IT, while the same growth is worth little without their participation. None of these factors is measured here; they are the mechanisms the pilot is designed to test.

### 3.7 Externalities read two ways

The system generates a structured record of absences that did not previously exist. Read one way it is a positive externality: properly governed, the data could support earlier academic advising [17]. Read the other way it is a negative one: the same record is a surveillance instrument, and once it exists the pressure to use it for engagement monitoring, risk scoring or discipline is hard to resist [20] [Tier B inference].

These are not two effects to be weighed against each other. They are the same data flow under different governance regimes, so the positive externality cannot be captured without creating the negative one. Purpose limitation must therefore be structural rather than a policy statement attached to the system: instructors receive the accommodation and never the reason or the certificate, decisions remain human, retention is fixed and audited. A limit that cannot be enforced technically should be assumed to erode.

### 3.8 What the analysis changes

Three conclusions follow, each revising a Week 13 claim. The competitive claim narrows: SAAS is not a superior form but an attempt to standardise decisions, and its advantage is organisational. The adoption claim narrows: the binding constraint is Registry ownership and complement availability, not software readiness. The benefit claim narrows: consistency is demonstrable in a pilot, while fairness and time savings remain hypotheses.

## 4. Business Model and Innovation Strategy

### 4.1 Three parties, not one

The project has users, a buyer and a payer, and they are not the same people. Students are users, and a buyer utility map locates their pain in Use, where the outcome depends on whom they ask. Instructors are users too, but their relation to the system is operational — they apply an accommodation rather than request one — and their pain is also in Use, in time spent negotiating. The Registry, and through it the university, is buyer and payer: it holds the budget, carries the institutional and legal risk, and its pain sits in Maintenance.

Set out as a buyer utility map [Tier B inference]:

| Party | Pain location | SAAS supplies | Utility type |
|---|---|---|---|
| Students | Use | A rule instead of negotiation | Outcome certainty |
| Instructors | Use | A decision rather than a request to reconsider | Time saved |
| Registry | Maintenance | Policy configuration and audit record | Accountability |

The buyer's utility is therefore accountability rather than convenience, which is why the map must be addressed to the Registry rather than to the two user groups.

The separation is the most consequential feature of the model, because the party that feels the pain does not hold the budget. A student negotiating six assessments has strong reason to want the system and no means to procure it; a university that has never recorded a dispute has no felt reason to buy and full authority to do so. The proposition must be addressed to the buyer in the buyer's terms: accountability, auditability and institutional memory, not convenience.

### 4.2 The value proposition, and why it is hard to sell

For the buyer the value is fourfold [Tier B inference]: consistent decisions across comparable cases; a compliance-visible record of what was decided and on what basis; fewer disputes to reconstruct; and institutional memory that survives staff turnover. None of these is a saving, and no saving is claimed.

The difficulty is that the value is a public good inside the institution. It accrues to the university as a whole and cannot be withheld from a faculty that did not pay for it, so no single unit has a private incentive to fund it. Meanwhile the cost of the current arrangement is real but invisible — minutes of staff time across hundreds of cases, never appearing as a budget line. The arithmetic is simple enough to state. If a typical absence touches six assessments, if each takes three minutes of instructor time to negotiate, and if a programme of 200 students generates 200 requests a semester, the visible cost is zero and the invisible cost is 6 × 3 × 200 = 3,600 minutes, or sixty instructor-hours per programme per semester. These hours describe the cost side of the case, not the primary pilot metric; trace completeness leads the pilot metrics because it is the Registry's utility [Tier B inference]. Every input is an assumption rather than a measurement [Tier C estimate], since the report has no field data, but the structure is not an assumption: cost scales with assessments per absence, not with requests, which is precisely why the current process cannot see it. A buyer comparing a visible price with an invisible cost will rationally decline. That is the strongest argument against the commercial case, and the reason entry is framed as a sponsored pilot rather than a sale.

### 4.3 Revenue architecture

Three components follow from the cost structure: an annual licence for the software and its maintenance; a one-off integration fee for the work that dominates cost — SSO, SIS and LMS connection and the initial policy configuration; and ongoing configuration support as policy changes. Estimates are HK$30,000–80,000 for a single-programme pilot and HK$500,000–1,500,000 for campus deployment, with integration and configuration costed separately; these are estimates, not quotations [11].

The pricing logic is deliberate. A pure subscription would misprice the product, because the expense is not in delivering software but in connecting it and encoding policy; licence-only would leave the heaviest work unfunded. Procurement awards give an order-of-magnitude check, not a benchmark: RMB 41,000 for a student leave-request system at China University of Geosciences (Wuhan) in 2022 [25]; RMB 1,487,300 for an attendance-system upgrade at Beijing Electronic Science and Technology Institute in 2025 [24]; RMB 1,570,000 for an academic-affairs platform at Fujian University of Traditional Chinese Medicine in 2026 [26]. The scopes differ and none is a price for this system: they indicate only that a departmental pilot sits near the narrow-build level and campus integration near the platform level.

### 4.4 Competition: the substitute is the status quo

The strongest competitor is not a product but the status quo, which costs nothing to procure, is already installed, and distributes its cost invisibly. Email, forms, LMS modules and attendance platforms are adjacent tools, each addressing a fragment. The campus's enterprise messaging and approval platform is the closest substitute, and the comparison should be precise: it routes an approval well, and it neither models what happens to six affected assessments nor produces an accommodation record.

The honest risk is different. A platform vendor with an installed base could add accommodation workflow as a feature and would hold a distribution advantage the project cannot match. The defence is not technical: it is the policy model, the encoded local rules and the accumulated case history, none of which transfers with the software. That defence is real but narrow, and it implies that the most plausible commercial form may be a module inside an existing platform rather than a standalone product (Section 7).

### 4.5 Resources, complements and the ecosystem choice

The resources required are mostly not software: policy configuration expertise held by the Registry, integration engineering held by IT, privacy and legal review, and the change management needed to move staff from triage to case management. The project has built the software and possesses none of the rest.

Because the timetable feed, identity and policy ownership are prerequisites, the innovation must operate inside an ecosystem and cannot stand alone [2]. SAAS therefore cannot be sold to individual students or instructors, because without institutional authority it resolves nothing. A consumer app for students to manage their own absences was considered and rejected: it would add a seventh channel rather than replace six, and hold no authority to decide.

### 4.6 Entry: when, and how

Entry should be an early-follower move into one high-conflict programme, sponsored by a director with budget authority, over one semester, with metrics registered in advance. A sponsored pilot is the only mechanism that converts an invisible cost into a visible one, by measuring it in one place.

Accelerators are institutional events rather than marketing: a contested decision that exposes the missing record, staff turnover that erases institutional memory, or a decision to replace an ageing attendance system, as Manchester's 2021 pilot of a new online system illustrates [21][23]. Retardants are the IT integration queue, the privacy review, and the habit of the incumbent process. None of the accelerators can be manufactured, so the strategy is to be ready when one occurs.

## 5. Social Impact, Risks, and Trade-offs

### 5.1 Who gains, who bears the cost

The gains are unevenly distributed and so are the costs [Tier B inference]. Students with recurring conditions gain most, because they disclose repeatedly under the current process. Students who write less persuasive English or lack a prior relationship with an instructor also gain, because the outcome no longer depends on advocacy. Instructors gain time, little per case; the Registry gains an auditable record.

The costs fall on different parties [Tier B inference]. Staff who triage requests would move to case management, a skills change that may be experienced as a loss of autonomy. Students without reliable digital access bear a new burden, and this deserves emphasis: formalising evidence requirements can convert an accommodation granted on a student's word into one requiring a document, disadvantaging exactly the students least able to obtain one — those who cannot afford a consultation, or who were seen without paperwork. A system that improves consistency can therefore reduce access. Instructors who valued discretion lose it, and every absence record now sits in one place, so a breach is institution-wide rather than confined to one inbox.

### 5.2 Positive social value, and its limit

The social value is that outcomes become a function of published criteria rather than of rhetorical skill. UK sponsor duties and the Australian National Code both require institutions to keep auditable records and apply published rules in attendance-related decisions [6][7]. Neither is a fairness standard and neither applies in China (Section 6.2). The inference I draw from them, which neither instrument states, is that documentation rather than discretion is what makes such decisions answerable.

Its limit should be stated rather than glossed. Consistency is not fairness. A rule applied uniformly can be uniformly wrong for the cases it did not anticipate, and those are often the cases where discretion mattered most [20]. The design answer is not to claim fairness but to preserve a documented exception route alongside the standard path, so that consistency does not become the reason a legitimate exception is refused.

### 5.3 Negative externalities and function creep

The most serious risk is function creep. A record created to resolve an accommodation is also a record of attendance, engagement and, over time, behaviour. The path runs from absence tracking to engagement monitoring to behaviour tracking to risk profiling, and each step is defensible in isolation. The first step is already normal practice: one Sino-foreign campus in China monitors attendance and engagement through a named set of systems and states that the resulting data may be retained for six years after a student leaves [8]. Once the data exists, the argument for using it is always available [17][19][20].

Three consequences follow. Risk scoring could stigmatise the students it is meant to help, since a student flagged as high-risk may be treated differently by staff who see the flag. Automation bias could convert human review into ratification [Tier B inference]. And centralisation increases the severity of any breach. There is also an employment dimension: a system that records staff decisions can be read as monitoring staff as well as students.

### 5.4 Trade-offs

Four trade-offs are real and are not resolved by better design. Standardisation against discretion (Section 3.4). Auditability against data minimisation: a record detailed enough to be useful is also a record that must be retained, and retention is itself a risk. Efficiency against due process, since faster resolution narrows the window in which a student can contest a decision. And institutional control against lock-in: if a vendor holds the policy configuration, the advantage of Section 3.4 becomes a dependency.

### 5.5 Managing the risks

The mitigations that matter are structural, because a limit depending on good intentions will erode. Purpose limitation should be enforced by the data model: the medical reason is recorded for the decision and not propagated to the instructor's view. Data minimisation should extend to the evidence itself. The prototype requires the certificate to be attached, and the proposed change is to store verification status and expiry instead of the image, which removes both the retention risk and the third-party medical data problem.

Access should be role-scoped, with students seeing only their own record. Retention should be fixed and deletion audited. Decisions should remain human, with any analytical assistance advisory and refusable. The assisted non-digital route should be maintained, and multilingual support — planned but not yet built — should be completed before any pilot including students who do not work in English. And the legal basis must be established before the pilot rather than after it. Under the Personal Information Protection Law, medical health information is sensitive personal information, processable only for a specific purpose, with sufficient necessity and strict protection measures (Article 28); it requires separate consent (Article 29) and an impact assessment completed before processing begins (Article 55). Retention must be limited to the shortest period necessary (Article 19), and, if the university is treated as an organisation exercising public administrative functions, storage within the jurisdiction would also be required (Articles 36–37) — a question that turns on its legal character and has not been reviewed by counsel, though domestic hosting removes the cross-border question in any case [27]. The Data Security Law and Cybersecurity Law [28][29] set the wider statutory context, but no specific provision from either is relied on here. These are preconditions, not features.

## 6. Response to Presentation Feedback

Three items of feedback from the Week 13 presentation required substantive change rather than acknowledgement.

### 6.1 Who can see the record

Anna, a classmate, asked who would have access to a student's absence and medical information. I answered that only faculty and admin would see it. That answer was too coarse. A central record changes the risk even where formal access is unchanged: today a medical reason reaches one instructor in one email [Tier B inference], whereas a central record makes it available to anyone with access.

The presentation had already answered a narrower question. Instructors receive the accommodation and never the medical reason, because that separation was designed in from the ideation stage. What it had not said was which other roles could see the record.

In this report I define access by role: the student's own record; the instructors of affected assessments, limited to the accommodation; the Registry and programme office, for administrative fields only; and no one else. The structural privacy of Section 2.3 was not created by Anna's question. It was defended here, then written as a rule about roles, and that rule is what Section 5.5 depends on.

### 6.2 The legal basis, and medical data held in China

Prof. Li asked which legal framework governs the system, how privacy is assured, whether third-party medical data would be involved, and how the proposal relates to systems the campus already operates. This was the most valuable criticism, because my answer at the time was not a position. For privacy and the third-party medical data, I said we might hire a cybersecurity specialist. On the legal side, I said I was willing to look into the law more deeply. Those were intentions, not findings.

The presentation had cited FERPA, the GDPR, UK sponsor duties and the Australian National Code [6][7][9][10]. None of these governs a medical record held on a campus in mainland China. The compliance argument was borrowed from the wrong jurisdictions and did not support the claim it was attached to.

This report is where I did that work. It re-anchors the analysis in Chinese law and simplifies the data model so that the hardest question does not arise. Medical health information is sensitive personal information under the Personal Information Protection Law, requiring a specific and necessary purpose, separate consent and an impact assessment, with storage inside the jurisdiction if the institution falls within the Act's state-organ provisions [27]. The third-party medical data question can then be avoided rather than answered: the system need not ingest a certificate from any external source. The proposal is to record that evidence was verified and when it expires, leaving the document with the student or with the Registry under its own retention rules — a change from the prototype, which currently stores the uploaded file.

Two things changed in the proposal, though neither has been implemented in the prototype. Legal and privacy review became a precondition of the pilot rather than a task scheduled after it, and the proposed data model would no longer retain the certificate image. This remains a proposed compliance position, not a verified one; it has not been reviewed by counsel.

### 6.3 Why build this when the campus already has a platform

Prof. Li also asked how the proposal relates to the enterprise platform the campus already operates. The question attacks both the problem statement and the claimed advantage: if an approval workflow already exists, the gap may be smaller than the presentation implied.

My answer in the room was that I could build this specifically for students, make it cheaper, and offer one hub or thrust on campus a free pilot in exchange for feedback and help fixing the problems. Looking back, that answer conceded too little. It treated the platform as irrelevant when it is closer to a complement.

The position in this report is a partial concession. The platform is a complement rather than a substitute: it routes approvals and delivers notifications well, and it neither models the academic consequence of an absence nor produces an accommodation record. But it could host a lightweight version of this workflow, and I do not claim otherwise. Whether it could also support the two-stage routing and the per-assessment resolution this design requires is a question I have not tested [untested]; if it could not, the module would be a build rather than a configuration, and the concession would be smaller than it now appears. The differentiation is therefore narrower than presented: it rests on the decision model and the encoded policy knowledge, not on the absence of alternatives.

Two things changed in the proposal. The competitor analysis in Section 4.4 was rewritten to treat the incumbent platform as the closest substitute and to name its distribution advantage. And an alternative was added to Section 7 — delivering the workflow as a module inside the existing platform — now the second-preferred recommendation rather than an afterthought.

## 7. Final Recommendation

The recommendation is to proceed, but only as a bounded pilot in one high-conflict programme, and only if four conditions are met before it begins.

The conditions are: demonstrated feasibility of the SIS, LMS and SSO connection, since without a live timetable the system cannot identify affected assessments; written acceptance by the Registry of policy ownership, since without an owner the configuration cannot be maintained; completion of legal and privacy review under the Personal Information Protection Law; and pre-registered metrics with a stopping rule agreed in advance.

The buyer utility map determines the pilot design. Because the Registry's utility is accountability rather than time saved, the pilot's sponsor must be the Registry or a director with budget authority, and the first metric must be trace completeness, not instructor hours alone. Students and instructors experience their utility in Use, so they cannot be the sponsor; they are the source of the evidence the pilot must produce.

Three metrics carry the test, in order of buyer relevance: completeness of the decision trace, instructor hours per case, and lead time between submission and resolution. The stopping rule should be stated as plainly as the goal. If the pilot cannot show a measurable reduction in instructor hours, or an improvement in trace completeness, or if the Registry will not own the policy, the project should stop. Scaling on the strength of a working prototype would be the expensive mistake, because the prototype is the part that is already finished.

Read in dominant-design terms [3][4][5], the pilot tests whether SAAS can become a candidate dominant design at the decision level; it does not seek to replace email as the form of a request. Success therefore means a repeatable resolution that the Registry will own, not a better-looking form.

Three alternatives were rejected. A campus rollout, because the complements are unproven and a failure at that scale would be costly and public. Delay until integration exists, because complements are unlikely to be built for an undemonstrated system and the learning requires a live setting. Abandonment, because the software exists, the problem is documented, and a bounded test costs less than continuing to resolve absences by correspondence.

The second-preferred option, if the first is not funded, is to deliver the workflow as a module inside the campus's existing platform. It preserves the decision model, sacrifices the standalone product, and converts the strongest competitor into a distribution channel — worse commercially, better institutionally.

The conclusion is narrower than the proposal it replaces, and the narrowing is the finding. The technical work is built and locally tested, the value claims remain hypotheses, and the binding constraint is not software but whether an institution will connect policy, data and accountability in one system. The contribution is not the prototype but the demonstration that the unit of work can be moved from the request to the consequence — and that moving it exposes which institutional commitments the change requires.

---

## AI declaration

Generative AI was used as an assistive tool in the preparation of this report and the accompanying prototype. ChatGPT (OpenAI) assisted with drafting and revising the English text and with checking citation style. Claude (Anthropic) assisted with code generation and test scripts for the prototype. The author supplied the project history, prototype design decisions, in-class responses and source materials; designed the routing policy, the tiered evidence framework and the pilot recommendation; and reviewed, verified and revised all AI-assisted output against the original sources. The arguments and analytical judgements are the author's responsibility, developed through that review process. The author takes full responsibility for the accuracy and integrity of the submitted work.

## References


[1] Foster, R. (1986). *Innovation: The Attacker's Advantage*. Summit Books.

[2] Teece, D. J. (1986). Profiting from technological innovation. *Research Policy*, 15(6), 285–305.

[3] Utterback, J. M., & Abernathy, W. J. (1975). A dynamic model of process and product innovation. *Omega*, 3(6), 639–656.

[4] Schilling, M. A. *Strategic Management of Technological Innovation* (7th ed.). McGraw-Hill.

[5] Li, R. G. (2026). *UCUG1800 Technology & Innovation: lecture slides, weeks 1–10*. HKUST(GZ).

[6] UK Home Office. (2026). *Student sponsor guidance, document 2: Sponsorship duties* (v10/2026, paras 7.15, 7.20, 7.22–7.27).

[7] Australian Government. (2026). *National Code of Practice 2018* (Compilation No. 2, standards 8.6.1, 8.8, 8.11).

[8] University of Nottingham Ningbo China. *Attendance and engagement regulations*, §§1.2, 1.5, and the Student Engagement Data Use Policy. https://www.nottingham.edu.cn/en/academic-services/student-registration/attendance-and-engagement.aspx (accessed 2 December 2026).

[9] United States Department of Education. *Family Educational Rights and Privacy Act*, 20 U.S.C. §1232g; 34 CFR Part 99.

[10] European Parliament and Council. (2016). *Regulation (EU) 2016/679: General Data Protection Regulation*.

[11] Li, J.-L. (2026). *SAAS: Student absence and academic accommodation system* (v1.20.0): README and SAAS-PAIN-POINTS. https://github.com/Jeng-linLi/student-absence-system

[12] University of Manchester. (2024). *SEAtS: Enhancing student engagement and attendance*. https://www.welcome.manchester.ac.uk/welcome-and-induction/teaching-and-learning/seats/ (accessed 2 December 2026).

[13] University of Bristol. (2026). *Attendance monitoring*. https://www.bristol.ac.uk/directory/visas/student-visa/attendance-monitoring-/ (accessed 8 December 2026).

[14] Soh, Z. W. (2024). *Digitalization and data management of lab attendance system*. Final Year Project, Nanyang Technological University. https://hdl.handle.net/10356/181197

[15] Elouan1411. (n.d.). *appAbsence: Full-stack PWA for student absence management*. GitHub. https://github.com/Elouan1411/appAbsence (accessed 2 December 2026).

[16] Khan et al. (2026). Serverless absence management. *MEJAST*, 9(1), 23–36. https://doi.org/10.46431/mejast.2026.9103 (accessed 2 December 2026).

[17] Rabelo, A. M., & Zarate, L. E. (2025). A model for predicting dropout of higher education students. *Data Science and Management*, 8(1), 72–85.

[18] 杭州电子科技大学 [Hangzhou Dianzi University]. (2020, 9 January). *中新网、人民网：浙江高校研发管理“神器”，集AI催课、智能签到于一体* [Zhejiang university develops a management tool combining AI class reminders and smart check-in]. https://www.hdu.edu.cn/2020/0109/c721a220942/page.htm

[19] Aulck, et al. (2016). *Predicting student dropout in higher education* (arXiv:1606.06364). ICML 2016 Data4Good Workshop.

[20] Madaio, et al. (2021). *Beyond "fairness"* (arXiv:2105.08847).

[21] Rogers, E. M. (2003). *Diffusion of Innovations* (5th ed.). Free Press.

[22] Katz, M. L., & Shapiro, C. (1985). Network externalities, competition, and compatibility. *American Economic Review*, 75(3), 424–440.

[23] University of Manchester. (2021, 18 March). *A big step in student engagement and wellbeing*. StaffNet. https://www.staffnet.manchester.ac.uk/sep/news-events/display/?id=26031 (accessed 2 December 2026).

[24] 中国政府采购网 [China Government Procurement Network]. (2025). *北京电子科技学院考勤系统升级改造采购项目中标公告* [Announcement of the winning bid for the attendance-system upgrade at Beijing Electronic Science and Technology Institute] (Project No. ZC-AYB25136). http://www.ccgp.gov.cn/cggg/zygg/zbgg/202512/t20251215_25923172.htm

[25] 中国地质大学（武汉）信息化工作办公室 [Information Office, China University of Geosciences (Wuhan)]. (2022). *学生请假预约系统开发服务采购项目结果公示* [Result announcement: student leave reservation system development service] (Project No. 20221013). https://wlzx.cug.edu.cn/info/1007/1795.htm

[26] 中国政府采购网 [China Government Procurement Network]. (2026). *教务处教务综合管理服务平台采购项目结果公告* [Result announcement: academic affairs service platform, Office of Academic Affairs] (Purchaser: 福建中医药大学; Project No. [350001]FJKT[GK]2025021). http://www.ccgp.gov.cn/cggg/dfgg/zbgg/202602/t20260212_26175308.htm

[27] 全国人民代表大会常务委员会 [Standing Committee of the National People's Congress]. (2021). *中华人民共和国个人信息保护法* [Personal Information Protection Law of the People's Republic of China], Arts. 19, 28, 29, 36, 37, 55.

[28] 全国人民代表大会常务委员会 [Standing Committee of the National People's Congress]. (2021). *中华人民共和国数据安全法* [Data Security Law of the People's Republic of China].

[29] 全国人民代表大会常务委员会 [Standing Committee of the National People's Congress]. (2017). *中华人民共和国网络安全法* [Cybersecurity Law of the People's Republic of China].

[30] 香港中文大学（深圳）教务处 [Registry, The Chinese University of Hong Kong, Shenzhen]. *请假申请指引* [Guidelines for leave application]. https://registry.cuhk.edu.cn/page/352 (accessed 2 December 2026).

[31] 忻州师范学院学生工作部 [Student Affairs Department, Xinzhou Normal University]. *忻州师范学院学生考勤与请销假管理办法（修订）* [Measures for student attendance and leave, revised] (院学〔2018〕14号), Art. 7. http://xsc.xztu.edu.cn/info/1048/1867.htm (accessed 2 December 2026).

[32] 大连外国语大学商学院 [Business School, Dalian University of Foreign Languages]. *大连外国语大学商学院请假管理规定（试行）* [Leave regulations of the Business School, trial], coursework-leave procedure. https://sxy.dlufl.edu.cn/info/1126/5494.htm (accessed 2 December 2026).

[33] HKUST(GZ) Academic Registry Services. (2024). *Guides on study program (postgraduate studies)*, Leave from Study (PG). https://ars.hkust-gz.edu.cn/registration/guides-on-postgraduate-studies-pg/ (accessed 8 December 2026). Postgraduate rule; cited as an analogy only.

---

*Sources [12]–[16] and [18] are the peer comparison drawn on in Section 2.2; [17] and [19] are studies of dropout prediction used in Sections 3.7 and 5.3; [20] is a source on fairness; [21]–[23] support the adoption analysis; [24]–[26] are procurement benchmarks, not prices for this system. Course concepts draw on [1]–[5]; [8] is a published attendance-and-engagement regulation cited in Section 5.3; [11] is the author's own repository documentation and is self-reported. References [27]–[29] are the governing instruments for a deployment in mainland China; [30]–[32] are published leave procedures at comparable institutions, cited for the process they specify rather than as evidence about this campus; [33] is a postgraduate-only Leave from Study rule, cited as an analogy for duration-tiered approvals and not as evidence about undergraduate classroom absence.*
