"""Write the synthetic seven-category fixtures (fictional RONIN program / AQ27 project, public S1000D default BREX).
Each case is a pair of BREX data modules: an upper layer (L1) and a lower layer (L2)."""
import sys
from pathlib import Path

OUT = Path(__file__).resolve().parent / "seven"
CTX = "http://www.s1000d.org/S1000D_4-1/xml_schema_flat/descript.xsd"

HEAD = '''<?xml version="1.0" encoding="UTF-8"?>
<!-- SYNTHETIC fixture for the ABLE seven-category engine tests. Fictional RONIN / AQ27 content. Not a real BREX. -->
<dmodule xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance" xsi:noNamespaceSchemaLocation="http://www.s1000d.org/S1000D_4-1/xml_schema_flat/brex.xsd">
  <identAndStatusSection>
    <dmAddress>
      <dmIdent>
        <dmCode modelIdentCode="{mic}" systemDiffCode="A" systemCode="00" subSystemCode="0" subSubSystemCode="0" assyCode="00" disassyCode="00" disassyCodeVariant="A" infoCode="022" infoCodeVariant="A" itemLocationCode="D"/>
        <language languageIsoCode="en" countryIsoCode="US"/>
        <issueInfo issueNumber="{issue}" inWork="00"/>
      </dmIdent>
      <dmAddressItems>
        <issueDate day="04" month="12" year="2026"/>
        <dmTitle>
          <techName>{title}</techName>
          <infoName>Business rules exchange data module</infoName>
        </dmTitle>
      </dmAddressItems>
    </dmAddress>
    <dmStatus issueType="new">
      <security securityClassification="01"/>
      <responsiblePartnerCompany enterpriseCode="RONIN">
        <enterpriseName>RONIN (synthetic)</enterpriseName>
      </responsiblePartnerCompany>
      <originator enterpriseCode="RONIN">
        <enterpriseName>RONIN (synthetic)</enterpriseName>
      </originator>
      <applic>
        <displayText>
          <simplePara>All</simplePara>
        </displayText>
      </applic>
      <brexDmRef>
        <dmRef>
          <dmRefIdent>
            <dmCode modelIdentCode="S1000D" systemDiffCode="A" systemCode="00" subSystemCode="0" subSubSystemCode="0" assyCode="00" disassyCode="00" disassyCodeVariant="A" infoCode="022" infoCodeVariant="A" itemLocationCode="D"/>
          </dmRefIdent>
        </dmRef>
      </brexDmRef>
      <qualityAssurance>
        <unverified/>
      </qualityAssurance>
    </dmStatus>
  </identAndStatusSection>
  <content>
    <brex>
      <contextRules rulesContext="{ctx}">
        <structureObjectRuleGroup>
{rules}
        </structureObjectRuleGroup>
      </contextRules>
    </brex>
  </content>
</dmodule>
'''


def rule_xml(rid, path, flag, values, use):
    out = [f'          <structureObjectRule id="{rid}">',
           f'            <objectPath allowedObjectFlag="{flag}">{path}</objectPath>',
           f'            <objectUse>{use}</objectUse>']
    for val, form, tail in values:
        attrs = f' valueForm="{form}"' if form else ""
        attrs += f' valueAllowed="{val}"'
        attrs += f' valueTailoring="{tail}"' if tail else ""
        out.append(f'            <objectValue{attrs}/>')
    out.append('          </structureObjectRule>')
    return "\n".join(out)


def brex(mic, issue, title, rules):
    return HEAD.format(mic=mic, issue=issue, title=title, ctx=CTX, rules="\n".join(rule_xml(*r) for r in rules))


V = lambda *vals, tail=None: [(v, "single", tail) for v in vals]

# (case, expected category, expected step, upper rule, lower rule)
CASES = [
    # --- Widening: lower path broader, nothing relaxed
    ("widen_predicate_dropped", "widening", "1W",
     ("UP-001", "//para[//dmCode/@infoCode='040']/@applicRefId", "2", [], "Reference applicability by id in descriptions."),
     ("LO-001", "//para/@applicRefId", "2", [], "Reference applicability by id.")),
    ("widen_ancestor_dropped", "widening", "1W",
     ("UP-002", "//emphasis/@emphasisType", "2", V("em01", "em02"), "Use em01 or em02."),
     ("LO-002", "//@emphasisType", "2", V("em01", "em02"), "Use em01 or em02.")),
    ("widen_longer_context_dropped", "widening", "1W",
     ("UP-003", "//procedure/mainProcedure/proceduralStep[not(ancestor::proceduralStep)]/para[@applicRefId and not(following-sibling::para)]/@applicRefId", "2", [], "Reference applicability in procedural steps."),
     ("LO-003", "//para/@applicRefId", "2", [], "Reference applicability by id.")),
    ("widen_values_narrowed", "widening", "3W",
     ("UP-004", "//emphasis/@emphasisType", "2", V("em01", "em02", "em03"), "Use em01 to em03."),
     ("LO-004", "//@emphasisType", "2", V("em01"), "Use em01.")),
    # broader path but values relaxed: Loosening (value tests decide)
    ("widen_but_values_relaxed", "loosening", "6",
     ("UP-005", "//emphasis/@emphasisType", "2", V("em01"), "Use em01."),
     ("LO-005", "//@emphasisType", "2", V("em01", "em02"), "Use em01 or em02.")),
    # --- Hardening: presence stricter, values not relaxed
    ("harden_allowed_to_required_equal_values", "hardening", "3H",
     ("UP-006", "//@securityClassification", "2", V("01", "02"), "Classify 01 or 02."),
     ("LO-006", "//@securityClassification", "1", V("01", "02"), "Classify 01 or 02 on every data module.")),
    ("harden_allowed_to_prohibited", "hardening", "3H",
     ("UP-007", "//qualityAssurance/unverified", "2", [], "Unverified data modules may be released."),
     ("LO-007", "//qualityAssurance/unverified", "0", [], "Do not release unverified data modules.")),
    ("harden_allowed_to_required_values_narrowed", "hardening", "3H",
     ("UP-008", "//dmCode/@learnEventCode", "2", V("A", "B", "C"), "Learn event codes A to C."),
     ("LO-008", "//dmCode/@learnEventCode", "1", V("A"), "Learn event code A is required.")),
    # stricter presence but values beyond U: Conflict (value tests decide)
    ("harden_but_disjoint_values", "conflict", "7",
     ("UP-009", "//dmCode/@learnEventCode", "2", V("A", "B"), "Learn event codes A and B."),
     ("LO-009", "//dmCode/@learnEventCode", "1", V("X"), "Learn event code X is required.")),
    # --- existing categories
    ("conflict_partial", "conflict", "8",
     ("UP-010", "//@securityClassification", "2", V("01", "02"), "Classify 01 or 02."),
     ("LO-010", "//@securityClassification", "2", V("01", "03"), "Classify 01 or 03.")),
    ("conflict_full_flags_0_vs_1", "conflict", "2",
     ("UP-011", "//@vitalWarningFlag", "0", [], "Do not use vitalWarningFlag."),
     ("LO-011", "//@vitalWarningFlag", "1", [], "Set vitalWarningFlag on every warning.")),
    ("loosening_flag_relaxation", "loosening", "3",
     ("UP-012", "//warning/@vitalWarningFlag", "0", [], "Do not use vitalWarningFlag."),
     ("LO-012", "//warning/@vitalWarningFlag", "2", [], "vitalWarningFlag may be used.")),
    ("narrowing_values_inside", "narrowing", "5",
     ("UP-013", "//emphasis/@emphasisType", "2", [("em01~em05", "range", None)], "Emphasis types em01 to em05."),
     ("LO-013", "//emphasis/@emphasisType", "2", V("em01", "em02"), "Use em01 or em02.")),
    ("overlap_lower_narrower_path", "overlap", "1",
     ("UP-014", "//para/@applicRefId", "2", [], "Reference applicability by id."),
     ("LO-014", "//para[//dmCode/@infoCode='040']/@applicRefId", "2", [], "Reference applicability by id in descriptions.")),
    ("duplicate_identical", "duplicate", "2",
     ("UP-015", "//@noteType", "0", [], "Do not use noteType."),
     ("LO-015", "//@noteType", "0", [], "Do not use noteType.")),
]


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    for case, cat, step, up, lo in CASES:
        d = OUT / case
        d.mkdir(exist_ok=True)
        (d / "L1.XML").write_text(brex("S1000D", "001", "S1000D default", [up]), encoding="utf-8")
        (d / "L2.XML").write_text(brex("RONIN", "004", "RONIN program", [lo]), encoding="utf-8")
    print(len(CASES), "cases written to", OUT)


if __name__ == "__main__":
    main()
