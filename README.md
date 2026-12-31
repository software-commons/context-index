# Context Index

**Context 1.0.0 is on hold.** Use the selected files for historical
replay only. Two protocol 75 checklists overstate the uncertainty about
experience. Read the [review and affected records](research/protocol-75-review.md)
before using the examples. The proposed revisions are outside the selection.

Context Index describes who is represented, which conditions were documented and what remains unknown. The 1.0.0 candidate includes [full records](knowledge/context.json), [executable knowledge](knowledge/knowledge.json), [reference cases](knowledge/cases.json) and [offline instructions](docs/release.md). Publication and current trust require a separate external decision.

## Applicability review

Use [conditions and worked examples](docs/applicability.md) for the third candidate (RC3). The dataset remains at 1.0.0 with projection schema and rules 1.1.0. All 22 population and protocol pairs have record-specific condition tables under registry/conditions/. The [renewed audit](research/functional-audit.md) maps requirements, tests and limitations. Previous output decisions have no authority over the new package.

## Development status

The first source snapshot covers 196 reviewed records. See [screening decisions](research/closure.md) and the [operation register](docs/interpretation.md). Protected adoption is complete. See [governance and decisions](docs/governance.md), the [research protocol](research/protocol.md), [evidence inventory](research/inventory.md) and [separate synthetic checks](docs/fixtures.md). Independent admission does not authorize publication.

### Data layout and maintenance

Reserve registry/candidates/ for stable candidate IDs and dispositions. Each registry/entities/xx/ID.json holds one opaque lowercase 32-hex-digit identity, where xx is the first two digits. Allocate independently of names and codes. The admission schema is schemas/domain/identity.json. See schemas/domain/entity.json for the separate fixture profile. Require a label, kind, status, aliases, exact claim digest and independent decision. Include publisher, scheme, edition, code and directional mappings where applicable in the bound value. Canonical admission additionally requires qualified field and relationship revisions, rights and independent review. Preserve prior labels as aliases, allocate new identities for splits or merges, retain retired IDs and derive reverse links from forward edges. Never overwrite historical releases.

Keep dated snapshots and current.json under registry/coverage/. Record methods in research/, evidence under sces/ and release selections separately from discovery. Generated views and offline packages are derived from frozen records. Add a compatible row or rule by issuing new immutable editions and replaying prior and new cases. Tests use isolated temporary directories. No synthetic inputs belong in the canonical registry.

## Purpose

Describe who does the work and where evidence applies. This domain merits independent stewardship because its identities, evidence, revisions, and maintenance cadence differ from those of its neighbors. A completed index should let a reader identify the relevant subject, distinguish its variants and conditions, trace its evidence, and understand where the answer is unknown.

## Information coverage

The intended inventory includes: Roles, occupations, skills, industries, business functions, geography, organization size bands, operating models, cohorts, classification editions and crosswalks. Include sourced applicability conditions for accessibility and jurisdiction. Records should preserve stable identities and aliases, applicable classifications and relationships, source editions, version or time boundaries, historical changes, and conditions that affect interpretation. Where quantities or results are relevant, record their units, method, context and uncertainty rather than treating a bare value as universal. Expected evidence includes versioned classification publishers, occupational surveys, scope documents and official applicability sources.

## Examples

These are illustrative modeling examples, not qualified research findings:

- A classification revision that splits one occupation into two retains an ambiguous crosswalk until evidence resolves it.
- Two overlapping professional populations cannot be added to estimate distinct users without accounting for overlap.

## Scope limits

Reference classifications at exact editions. Keep customer details, budgets and local policies private. Exclude worldwide legal and business directories.

[Software Commons knowledge architecture](https://github.com/software-commons/.github/blob/main/docs/KNOWLEDGE_ARCHITECTURE.md)

## Evidence and methodology

Use the [admission and screening register](research/closure.md), [operation register](docs/interpretation.md), [selection](sces/publication.json) and [candidate ledger](qualification/candidate.json) together. See [governance](docs/governance.md) for policy revisions. A successful build does not authorize a release.
