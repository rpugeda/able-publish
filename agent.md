The evaluation result categories describe the relationship between the three layers of BREX rules and are defined as follows, from most desirable to the least favorable:
Desirable Results
• Cohesive: Indicates that all rule layers evaluate cleanly with zero conflicts, overlaps, duplicates, gaps, or unnecessary drift—the rule chain functions as a single unified standard.
• Coherent: Indicates that all rule layers operate together smoothly with no conflicts or gaps, though minor, acceptable variations or explicit overrides exist across layers without breaking rule intent.
• Normalized: Indicates that all rule layers evaluate without conflicts or structural errors, with redundant or duplicated definitions cleanly reconciled into a consistent baseline.



Represents evaluation states where all rule layers remain structurally sound and free of conflicts or erosion, while surfacing benign redundancies or broad boundaries for maintenance and tightening consideration.
Advice/Neutral Results (Informational \& Hygiene)
• Overlapping: Indicates that two or more rule layers define identical or overlapping constraints without contradiction; safe to execute, though consolidation is advised to reduce maintenance noise.
• Permissive (Widened): Indicates that a lower rule layer leaves a rule open or broadens an inherited boundary without directly violating an upper layer; acceptable, though tighter scoping is recommended.



Represents evaluation states where lower rule layers weaken, bypass, or contradict upper-layer constraints, introducing structural gaps, validation blind spots, or irreconcilable conflicts that compromise rule enforcement.
Unfavorable Results (Escalating Severity)
• Disjointed (Warning): Indicates a structural disconnect, orphan reference, or continuity gap between rule layers where expected links or handoffs fail to connect cleanly.
• Fragmented (Critical Warning): Indicates broken coverage or missing rule segments across layers, leaving significant validation blind spots or incomplete enforcement.
• Fractured (Critical Error): Indicates a full or partial conflict between rule layers, creating direct contradictions that cannot be satisfied simultaneously.



Defines the formal governance criteria governing each compliance outcome, specifying the structural, semantic, and boundary conditions required across the three BREX layers to satisfy audit standards.
Layering Status Definitions
• Optimal: Indicates that all evaluated rule layers achieve exact structural and semantic alignment with zero findings across all categories, establishing a unified validation baseline free of overrides, redundancies, or drift. (Applies to: Cohesive)
• Compliant: Indicates that all evaluated rule layers satisfy upper-layer mandates without contradiction or rule erosion, permitting valid downward restrictions, reconciled duplicates, or advisory overlaps and widenings within authorized boundaries. (Applies to: Coherent, Normalized, Overlapping, and Permissive)
• Non-Compliant: Indicates that one or more lower rule layers weaken, bypass, or contradict upper-layer constraints—introducing structural disconnects, validation blind spots, or irreconcilable rule conflicts that fail governance requirements. (Applies to: Disjointed, Fragmented, and Fractured)



Other Action Items:
• Display BREX layer evaluation and BREX Layering Assessment Reports with max height and centered on screen upon launch while preserving the report height to width ratio (11 x 17, landscape). All columns and headers must be visible. If the user's screen is wider than the report window, the window shall launch at the max height and the window anchored at the left limit of the user's screen.

• When application is set to light mode, the 'Export results' window shall be displayed with dark mode accents with a 7.5pt light mode evaluate button blue border.

•When application is set to dark mode, the 'Export results' window shall be displayed with light mode accents with a 7.5pt dark mode evaluate button orange border.

•Reduce the line weight of the session result block border to 6.5pt and remove the black highlights and keep the existing gradient and gradient colors.

•Add 'BREX Chain Status: ' to precede evaluation result in session result block (Compliant, Non-compliant, etc.).

•Change the session result block text (lines 3 thru 6 only) font type and font size to match that of the subtitles in the report info section at the top left of the document (far left of the header). Text in line 2 shall remain unchanged.

•The text in line 1 shall be dark mode evaluate button orange (see attached screenshot of 'Evaluate' button on the GUI).

•Keep Export results window on top of all others.

• If applicable, remove all mention of 'Evaluation Results Definition' and the associated text/bullets etc. These definitions are expressed as 'Layering Status Definitions' elsewhere in the documents.



