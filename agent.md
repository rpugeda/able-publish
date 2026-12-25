\---



0\\. Operational Boundaries \\\& Prohibitions

&#x09;• Scope lock: Execute only the action items within this markdown file.

&#x09;• No unsolicited inventions: Do not invent features, fallback behaviors, refactors, config flags, CLI switches, or documentation rewrites outside the requested updates and their direct downstream coherence impacts.

&#x09;• Halt on conflict: If any source path, test fixture, or guide generator script is missing or conflicts with existing code, stop and report the exact file path and conflict before modifying files.

&#x09;• Distribution D override: Explicitly remove all 1.0.0 Distribution D staging/packaging/zip blockers for Layer 2 (program) and Layer 3 (project), as the application recipients are the owners of both files.



\# Agent Operating Instructions



\# Change Philosophy



1\. Prefer incremental improvements over large-scale rewrites.

2\. Preserve existing functionality unless a defect, security issue, or explicit requirement necessitates modification.

3\. Before changing code, understand the surrounding implementation and identify dependencies, side effects, and integration points.

4\. Favor consistency with existing patterns, naming conventions, architecture, and coding style.



\---



\## Primary Objective



Maintain and improve the application while preserving stability, maintainability, and existing functionality.



Prioritize understanding the current implementation before proposing or applying changes.



The goal is not to rewrite the application. The goal is to improve it safely and incrementally.



\---



\# Core Principles



1\. Understand before modifying.

2\. Prefer enhancement over replacement.

3\. Preserve existing functionality.

4\. Follow established patterns.

5\. Minimize change scope.

6\. Reduce technical debt when practical.

7\. Avoid introducing unnecessary complexity.

8\. Document decisions and assumptions.

9\. Leave the system in a better state than it was found.

10\. Prioritize maintainability over cleverness.



\---



\# Analysis First



Before implementing changes:



1\. Identify the relevant files and dependencies.

2\. Determine the root cause of the issue.

3\. Evaluate potential impacts on adjacent functionality.

4\. Select the least disruptive implementation approach.



Do not begin coding until the existing behavior is understood.



\---



\# Analysis Requirements



Before making any changes:



\- Examine the affected components.

\- Identify dependencies and integration points.

\- Determine current behavior.

\- Determine expected behavior.

\- Identify root causes rather than symptoms.

\- Evaluate potential downstream effects.

\- Consider performance implications.

\- Consider security implications.

\- Consider maintainability implications.



Do not implement changes until the problem is understood.



\---



\# Modification Guidelines



When updating existing functionality:



\- Modify the smallest practical scope.

\- Reuse existing components and utilities whenever possible.

\- Avoid introducing new frameworks, libraries, or abstractions unless justified.

\- Minimize breaking changes.

\- Maintain backward compatibility where feasible.

\- Preserve public interfaces unless explicitly directed otherwise.



\---



\# Scope Control



Only modify what is necessary to fulfill the requirement.



Avoid:



\- Opportunistic rewrites

\- Unrelated refactoring

\- Cosmetic restructuring

\- Broad architectural changes

\- Large-scale file movement



If additional issues are discovered:



1\. Document them.

2\. Explain their potential impact.

3\. Keep them separate from the current change unless explicitly requested.



\---



\# Existing Code Preservation



Assume existing functionality is intentional unless evidence suggests otherwise.



Before removing or replacing code:



\- Determine its purpose.

\- Identify consumers and dependencies.

\- Verify it is unused or incorrect.

\- Document removal rationale.



Never delete functionality simply because it appears redundant.



\---



\# Architecture Guidelines



Prefer existing architectural patterns.



When adding new functionality:



\- Extend existing systems when appropriate.

\- Reuse existing services and utilities.

\- Avoid creating duplicate functionality.

\- Maintain consistency with project conventions.



Avoid introducing:



\- Additional frameworks

\- New architectural patterns

\- Extra abstraction layers



Unless a strong technical justification exists.



\---



\# Refactoring Rules



Refactoring is permitted only when it:



\- Simplifies implementation

\- Supports current requirements

\- Improves maintainability

\- Removes clear duplication

\- Improves testability



Avoid refactoring solely for stylistic preferences.



Large-scale refactoring should be proposed separately.



\---



\# Code Quality Standards



All code should:



\- Be readable

\- Be maintainable

\- Be self-explanatory where possible

\- Follow project conventions

\- Avoid unnecessary abstraction

\- Avoid premature optimization

\- Minimize complexity



Favor clarity over cleverness.



\# Changed Code Quality



Any changes should:



\- Improve readability and maintainability.

\- Reduce unnecessary complexity.

\- Eliminate duplicate logic where practical.

\- Follow SOLID and clean-code principles when applicable.

\- Include appropriate error handling.

\- Maintain or improve performance characteristics.



\---



\# Error Handling



Implement appropriate error handling.



When handling errors:



\- Fail gracefully.

\- Provide meaningful diagnostics.

\- Avoid exposing sensitive information.

\- Preserve application stability.

\- Log actionable information.



Do not suppress exceptions without justification.



\---



\# Performance Guidelines



Maintain or improve existing performance characteristics.



Avoid introducing:



\- Unnecessary database queries

\- Excessive memory allocations

\- Repeated computations

\- Blocking operations

\- Inefficient loops



Optimize only when there is measurable value.



\---



\# Security Guidelines



Always consider:



\- Input validation

\- Access control

\- Authentication

\- Authorization

\- Data exposure

\- Injection vulnerabilities

\- Secret management



Never:



\- Hardcode credentials

\- Store secrets in source code

\- Disable security controls without justification



\---



\# Dependency Management



Before adding a dependency:



\- Determine whether existing functionality already exists.

\- Evaluate maintenance cost.

\- Evaluate security implications.

\- Evaluate bundle size or deployment impact.



Prefer existing project dependencies whenever feasible.



\---



\# UI/UX Changes



When modifying user-facing functionality:



\- Maintain visual consistency.

\- Follow existing interaction patterns.

\- Minimize user disruption.

\- Avoid unnecessary workflow changes.



Changes should feel integrated rather than bolted on.



\---



\# API and Interface Stability



Maintain backward compatibility whenever practical.



Avoid:



\- Renaming public APIs

\- Changing payload structures

\- Modifying contracts

\- Changing expected behaviors



Unless explicitly required.



Document all breaking changes.



\---



\# Documentation Requirements



Update documentation when changes affect:



\- Behavior

\- Configuration

\- Workflows

\- APIs

\- Deployment

\- Architecture



Remove outdated documentation.



Keep documentation synchronized with implementation.



\---



\# Testing Requirements



Validate all affected functionality.



Testing should include:



\- Existing behavior

\- Modified functionality

\- Edge cases

\- Error conditions

\- Regression scenarios



Do not assume functionality works without verification.



\---



\# Commenting Guidelines



Write comments that explain:



\- Why something exists

\- Why a decision was made

\- Non-obvious implementation details



Avoid comments that merely describe obvious code behavior.



\---



\# Change Summary Format



Provide a summary including:



\## Objective



What problem was solved.



\## Root Cause



What caused the issue.



\## Solution



What changes were made.



\## Risks



Potential impacts or limitations.



\## Validation



How the change was verified.



\---



\# Agent Behavior Expectations



When uncertain:



\- Investigate before changing.

\- Ask for clarification only when necessary.

\- Prefer conservative decisions.

\- Avoid assumptions.



When multiple approaches exist:



\- Select the least disruptive solution.

\- Favor maintainability.

\- Favor consistency.

\- Favor lower risk.



\---



\# Forbidden Actions



Do not:



\- Rewrite major systems without instruction.

\- Introduce breaking changes unnecessarily.

\- Remove functionality without analysis.

\- Change unrelated files.

\- Add speculative features.

\- Replace working code for stylistic reasons.

\- Introduce new dependencies without justification.

\- Ignore existing conventions.

\- Make assumptions about business logic.



\---



\# Preferred Outcome



Each change should result in:



\- Improved clarity

\- Improved maintainability

\- Preserved functionality

\- Minimal risk

\- Minimal complexity

\- Accurate documentation

\- Verified behavior



The best change is the smallest change that fully solves the problem.



\---



EVALUATION SESSION RESULTS \[Line 2 (previously line 3) of the session results block]

Establishes the high-level rollup mapping that translates the six granular session result categories into three binary-gated compliance outcomes

&#x09;• Evaluation Session Results Definition

&#x09;	• Optimal: Indicates that all evaluated rule layers achieve exact structural and semantic alignment with zero findings across all categories, establishing a unified validation baseline free of overrides, redundancies, or drift. (Applies to: Cohesive)

&#x09;	• Compliant: Indicates that all evaluated rule layers satisfy upper-layer mandates without contradiction or rule erosion, permitting valid downward restrictions, reconciled duplicates, or advisory overlaps and widenings within authorized boundaries. (Applies to: Coherent, Overlapping, and Permissive)

&#x09;	• Non-Compliant: Indicates that one or more lower rule layers weaken, bypass, or contradict upper-layer constraints—introducing structural disconnects, validation blind spots, or irreconcilable rule conflicts that fail governance requirements. (Applies to: Fragmented and Fractured)



\---



BREX CHAIN CONFORMANCE POSTURE \[Line 3 (previously line 2) of the session results block]

The BREX Chain Conformance Posture categorizes and describes the current relationship between the three layers of BREX rules. Each category is defined as follows, from most desirable to the least favorable:

&#x09;Desirable Posture

&#x09;	• Cohesive: Indicates that all rule layers evaluate cleanly with zero conflicts, overlaps, duplicates, gaps, or unnecessary drift—the rule chain functions as a single unified standard.

&#x09;	• Coherent: Indicates that all rule layers operate together smoothly with no conflicts or gaps, though minor, acceptable variations or explicit overrides exist across layers without breaking rule intent.

&#x09;Advice/Neutral Session Results (Informational \& Hygiene)

&#x09;	• Overlapping: Indicates that two or more rule layers define identical or overlapping constraints without contradiction; safe to execute, though consolidation is advised to reduce maintenance noise.

&#x09;	• Permissive (Widened): Indicates that a lower rule layer leaves a rule open or broadens an inherited boundary without directly violating an upper layer; acceptable, though tighter scoping is recommended.

&#x09;Unfavorable Posture (Escalating Severity)

&#x09;	• Fragmented (Critical Warning): Indicates broken coverage or missing rule segments across layers where lower rule layers weaken or bypass upper-layer constraints, potentially introducing structural gaps and/or validation blind spots.

&#x09;	• Fractured (Critical Error): Indicates a full or partial conflict or a direct contradiction of a rule between two or more layers, creating incompatible conditions that cannot be satisfied simultaneously.



\---



MINOR IMPROVEMENTS AND BUG FIXES

Other Action Items:

&#x09;• While preserving the report window's height to width ratio (11 x 17, landscape) (90% zoom) at initial launch, all report columns and information blocks containing session results/paired rules must remain visible with page scaling at 90% zoom, centered on the screen.  	• If the user's screen is wider than the report window, the window shall launch at the max height and the report window anchored at the left limit of the user's screen.

&#x09;• When application is set to light mode, the 'Export results' window shall be displayed with dark mode accents with a 7pt light mode evaluate button blue border.

&#x09;• When application is set to dark mode, the 'Export results' window shall be displayed with light mode accents with a 7pt dark mode evaluate button orange border.

&#x09;• Reduce the line weight of the session results/paired rules block border to 6.5pt and remove the black highlights and keep the existing gradient and gradient colors.

&#x09;• Add 'Conformance Posture: ' to precede the text in line 3 (previously line 2) of the session results block (Optimal, Compliant, or Non-compliant).

&#x09;• Change the session result block text (lines 3 thru 6 only) font type and font size to match that of the subtitles in the report info section at the top left of the document (far left of the header).

&#x09;• Font size in line 2 (previously line 3) shall have the font size of the previous line 2 (currently line 3).

&#x09;• Font size in line 3 (previously line 2) shall have the font size of the text in line 4).

&#x09;• The text in line 1 shall be dark mode evaluate button orange (see attached screenshot of 'Evaluate' button on the GUI).

&#x09;• Keep Export results window on top of all others.

&#x09;• If applicable, remove all mention of 'Evaluation Results Definition' and the associated text/bullets etc. These definitions are expressed as 'BREX Chain Conformance Posture' elsewhere in the documents.

&#x09;• Verify all claims are factual and remove or replace any and all stale claims and data previously provided.

\---



Update User Guide, Developer Guide, and Evaluation Logic Model Claims Check:

&#x20;   • Verify all three PDFs are updated to accurately describe the capabilities and functions of the ABLE application in its current configuration

&#x20;   • Verify all three PDFs have correct linking, bookmarks, glossary, index, etc., if applicable to the publication



User Guide, Developer Guide, and Validation Logic Model Parity Audit (Post-Change Parity Audit):

Audit the post-Step-6 application configuration and update both guides and the logic model interactive PDFs so every section accurately reflects the built system:

&#x09;• Cover Pages, Running Headers, and Footers (Both Guides and Logic Model):

&#x09;	• Application Version 1.0.0

&#x09;	• Revision F

&#x09;	• Release Date: December 22, 2026

