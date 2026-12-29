"""Independent boundary and contrary examples, without importing a projection or engine."""


def examples(record, keys):
    def four(name, source, cases):
        for category, (args, expected) in zip(("positive", "negative", "boundary", "conflict"), cases, strict=True):
            record(name, category, expected, id=keys[source], **args)

    four("code", "SOC-2010-15-1132", [
        (dict(owner="BLS", scheme="SOC", edition=edition, code=code), result) for edition, code, result in [
            ("2010", "15-1132", True), ("2010", "15-1133", False),
            ("2010", "", None), ("2018", "15-1252", None)]])
    four("profile-item", "onet-15-1299.03", [
        (dict(item=item), result) for item, result in [
            ("task/16234", True), ("LV/2.A.1.f", False), ("IM/2.A.1.f", True), ("2.A.1.f", None)]])
    four("attribute", "protocol-13-cohort", [
        (dict(term=term, present=state), expected) for term, state, expected in [
            ("ten-digit-touch", True, True), ("arthritis", True, False),
            ("anti-inflammatory-use", False, True), ("negative-phalen-alone", True, None)]])
    four("measure", "protocol-6-cohort", [
        (dict(term="women-right-middle-length", amount=amount, unit="hundredth-cm"), expected)
        for amount, expected in [(756, True), (772, False), (770, True), (771, None)]])
    four("clause", "protocol-8-cohort", [
        (dict(term="large", left=a, right=b), result) for a, b, result in [
            ("matched", "matched", True), ("contradicted", "contradicted", False),
            ("contradicted", "matched", True), ("unresolved", "contradicted", None)]])
    for source, term, unit, below, at in [
        ("study-0", "split-experience", "days", 2, 3),
        ("protocol-8-cohort", "touch-ability", "wpm", 29, 30),
        ("protocol-13-cohort", "standard-use", "hours-per-week", 19, 20),
        ("protocol-18-cohort", "touch-ability", "wpm", 44, 45),
        ("protocol-19-cohort", "touch-ability", "wpm", 39, 40),
        ("protocol-20-cohort", "conventional-use", "minutes-per-workday", 119, 120),
        ("protocol-31-cohort", "school-grade", "grade", 6, 7),
        ("protocol-32-cohort", "qwerty-use", "times-per-week", 3, 4),
        ("protocol-46-cohort", "laptop-touch-10min", "hundredth-wpm", 3500, 3501),
        ("protocol-69-cohort", "self-reported-ability", "wpm", 39, 40),
        ("ci01-home-language", "age", "years", 4, 5),
        ("ci01-workplace", "age", "years", 15, 16),
        ("ci01-original", "original-effective", "YYYYMMDD", 20010219, 20010220),
        ("ci01-delay", "compliance", "YYYYMMDD", 20180117, 20180118),
        ("ci01-correction", "conditional-effective", "YYYYMMDD", 20180322, 20180323),
        ("susb-frame", "multi-unit", "establishments", 1, 2),
    ]:
        for amount, expected in [(below, False), (at, True)]:
            record("measure", "boundary", expected, id=keys[source], term=term, unit=unit, amount=amount)
    for source, term, present in [
        ("study-2", "everyday-eye-tracking-communication", True),
        ("protocol-2-cohort", "novice-pilot", False),
        ("protocol-4-cohort", "prior-bci", False),
        ("protocol-7-cohort", "formal-touch-training", True),
        ("protocol-34-access", "intracortical", True),
        ("protocol-42-cohort", "touch-typing", False),
        ("protocol-47-cohort", "prior-eye-tracker", False),
        ("protocol-66-cohort", "self-reported-40-wpm-ability", True),
        ("protocol-74-access", "pressure-input", True),
        ("protocol-75-access", "regular-and-alternative-text-entry", True),
        ("protocol-77-access", "qwerty-reference-last", True),
        ("ci01-legacy", "altered-on-or-after-20180118", False),
        ("ci01-nation", "puerto-rico", False),
        ("ci01-revised", "incidental-contractor-ict", False),
        ("ci01-input", "assistive-hardware", False),
        ("ci01-output", "sole-audible-information-action-or-prompt", False),
    ]:
        for state in (True, False):
            record("attribute", "positive" if state == present else "negative", state == present,
                   id=keys[source], term=term, present=state)
    for day, result in [(20230229, None), (20171399, None), (201703210, None), (20240229, True)]:
        record("effective", "boundary", result, id=keys["ci01-delay"], day=day)
    four("field-code", "ci01-state-ca", [
        (dict(field=field, value=value, edition="STATE-STUSAB-STATE-NAME-STATENS-HTTP-Last-Modified-2013-03-13"), result) for field, value, result in [
            ("STATE", "06", True), ("STATE", "36", False), ("STATENS", "01779778", True), ("STATE", "6", None)]])
