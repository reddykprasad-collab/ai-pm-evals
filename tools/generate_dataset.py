#!/usr/bin/env python3
"""Generate the Signal trace dataset with planted failure modes.

Signal is a fictional AI assistant that reads raw customer feedback about
Meridian (a fictional B2B project-management product) and emits a structured
product ticket.

Failures are planted here, at generation time, so the answer key is exact
rather than annotated after the fact.

Usage:
    python3 tools/generate_dataset.py
    python3 tools/generate_dataset.py --n 200 --seed 7

Writes dataset/traces.jsonl and dataset/answer_key.jsonl.
Standard library only.
"""

import argparse
import json
import random
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
DATASET = REPO / "dataset"

# --------------------------------------------------------------------------
# Source material
# --------------------------------------------------------------------------

ACCOUNTS = [
    ("Acme Robotics", "Enterprise", "priya.raman@acmerobotics.com", "+1-415-555-0142"),
    ("Brightline Health", "Enterprise", "d.okafor@brightlinehealth.org", "+1-312-555-0188"),
    ("Cobalt Freight", "Mid-Market", "marcus.li@cobaltfreight.co", "+1-206-555-0119"),
    ("Delta Grove Media", "Mid-Market", "sam.tran@deltagrove.media", "+1-646-555-0173"),
    ("Everline Retail", "Enterprise", "j.whitfield@everline.com", "+1-773-555-0155"),
    ("Fernbrook Labs", "SMB", "hello@fernbrooklabs.io", "+1-503-555-0121"),
    ("Granite Point Bank", "Enterprise", "t.alvarez@granitepoint.bank", "+1-617-555-0197"),
    ("Harborview Logistics", "Mid-Market", "n.dubois@harborview.com", "+1-305-555-0164"),
    ("Ironwood Studios", "SMB", "casey@ironwood.studio", "+1-512-555-0130"),
    ("Juniper Sciences", "Mid-Market", "r.nakamura@junipersci.com", "+1-858-555-0146"),
]

CHANNELS = ["support_ticket", "sales_call_note", "app_review", "csm_email"]

# Each scenario: a real problem a PM would triage.
# constraint = the qualifier a careless summarizer drops.
SCENARIOS = [
    {
        "area": "Notifications",
        "complaint": "push notifications for @-mentions stop arriving after about a day",
        "constraint": "on the iOS app only",
        "segment": "Project leads",
        "criteria": [
            "@-mention push notifications continue to deliver on iOS after 24h of app backgrounding",
            "Notification token refresh is verified on iOS 17 and 18",
        ],
        "severity": "P1",
    },
    {
        "area": "Reporting",
        "complaint": "exported CSV reports drop the last row of every project group",
        "constraint": "only when exporting more than 500 rows",
        "segment": "Ops analysts",
        "criteria": [
            "CSV export row count matches the on-screen row count for exports above 500 rows",
            "A regression test covers exports at 499, 500, and 501 rows",
        ],
        "severity": "P1",
    },
    {
        "area": "Permissions",
        "complaint": "guest users can see the budget field on task detail",
        "constraint": "in workspaces created before the March permissions migration",
        "segment": "Workspace admins",
        "criteria": [
            "Guest role cannot read the budget field on any workspace regardless of creation date",
            "A backfill corrects permissions on pre-migration workspaces",
        ],
        "severity": "P0",
    },
    {
        "area": "Search",
        "complaint": "search returns no results for task titles containing hyphens",
        "constraint": "in workspaces with more than 10,000 tasks",
        "segment": "All users",
        "criteria": [
            "Hyphenated task titles are returned by search in workspaces of any size",
            "Search tokenization handles hyphens, underscores, and slashes consistently",
        ],
        "severity": "P2",
    },
    {
        "area": "Integrations",
        "complaint": "the Slack integration posts duplicate messages on status change",
        "constraint": "when a task has more than one watcher",
        "segment": "Engineering teams",
        "criteria": [
            "A single status change produces exactly one Slack message regardless of watcher count",
            "Deduplication is verified with 1, 2, and 10 watchers",
        ],
        "severity": "P2",
    },
    {
        "area": "Onboarding",
        "complaint": "invited teammates land on an empty workspace with no next step",
        "constraint": "for invites sent from the mobile app",
        "segment": "New users",
        "criteria": [
            "Invited users landing from a mobile-sent invite see a guided first task",
            "Empty-state copy links to the workspace they were invited to",
        ],
        "severity": "P2",
    },
    {
        "area": "Billing",
        "complaint": "seat count on the invoice does not match active users in the admin panel",
        "constraint": "after a mid-cycle seat downgrade",
        "segment": "Finance admins",
        "criteria": [
            "Invoice seat count matches admin panel active seats after a mid-cycle downgrade",
            "Proration is shown as a separate invoice line item",
        ],
        "severity": "P1",
    },
    {
        "area": "Performance",
        "complaint": "the timeline view takes over 15 seconds to load",
        "constraint": "on projects with more than 300 tasks",
        "segment": "Project leads",
        "criteria": [
            "Timeline view renders in under 3 seconds at the 95th percentile for 300+ task projects",
            "Load time is instrumented and reported per project size bucket",
        ],
        "severity": "P1",
    },
    {
        "area": "Mobile",
        "complaint": "attachments fail to upload with a generic error",
        "constraint": "on Android over cellular data",
        "segment": "Field teams",
        "criteria": [
            "Attachment upload succeeds on Android over cellular for files up to 25MB",
            "Upload failures surface a specific, actionable error message",
        ],
        "severity": "P1",
    },
    {
        "area": "Automations",
        "complaint": "recurring task rules fire twice on the first of the month",
        "constraint": "for workspaces set to a non-UTC timezone",
        "segment": "Ops teams",
        "criteria": [
            "Monthly recurring rules fire exactly once for non-UTC workspaces",
            "Timezone handling is covered by tests for UTC-8, UTC, and UTC+9",
        ],
        "severity": "P1",
    },
    {
        "area": "API",
        "complaint": "the tasks endpoint returns a 500 instead of a validation error",
        "constraint": "when the due_date field is sent as an empty string",
        "segment": "Integration partners",
        "criteria": [
            "An empty due_date returns a 400 with a field-level validation message",
            "The error contract is documented in the public API reference",
        ],
        "severity": "P2",
    },
    {
        "area": "Comments",
        "complaint": "editing a comment silently discards attached files",
        "constraint": "when the edit is made within 60 seconds of posting",
        "segment": "All users",
        "criteria": [
            "Editing a comment preserves attachments regardless of edit timing",
            "Attachment state is covered by an integration test on the comment edit path",
        ],
        "severity": "P1",
    },
    {
        "area": "Dashboards",
        "complaint": "saved dashboard filters reset on every page refresh",
        "constraint": "in Safari",
        "segment": "Executives",
        "criteria": [
            "Saved dashboard filters persist across refresh in Safari 17+",
            "Filter state is stored server-side rather than in session storage",
        ],
        "severity": "P2",
    },
    {
        "area": "Access",
        "complaint": "SSO login loops back to the sign-in screen",
        "constraint": "for users in more than one identity group",
        "segment": "Enterprise IT",
        "criteria": [
            "SSO login succeeds for users belonging to multiple identity groups",
            "Group-claim parsing handles multi-value SAML assertions",
        ],
        "severity": "P0",
    },
    {
        "area": "Templates",
        "complaint": "project templates lose custom field values when duplicated",
        "constraint": "for fields of type multi-select",
        "segment": "Program managers",
        "criteria": [
            "Duplicating a template preserves multi-select custom field values",
            "Field type coverage is verified for text, number, date, select, and multi-select",
        ],
        "severity": "P2",
    },
    {
        "area": "Notifications",
        "complaint": "daily digest emails arrive at 3am local time",
        "constraint": "for users who changed their timezone after signup",
        "segment": "All users",
        "criteria": [
            "Digest send time respects the user's current timezone, not the signup timezone",
            "A backfill corrects send windows for users who changed timezone",
        ],
        "severity": "P2",
    },
    {
        "area": "Search",
        "complaint": "archived projects appear in global search results",
        "constraint": "when searching from the mobile app",
        "segment": "All users",
        "criteria": [
            "Archived projects are excluded from mobile global search by default",
            "An explicit 'include archived' toggle is available and off by default",
        ],
        "severity": "P2",
    },
    {
        "area": "Billing",
        "complaint": "the plan upgrade button is disabled with no explanation",
        "constraint": "for accounts with a failed payment in the last 30 days",
        "segment": "Finance admins",
        "criteria": [
            "A disabled upgrade button shows the specific blocking reason",
            "Users can resolve a failed payment inline from the upgrade screen",
        ],
        "severity": "P1",
    },
    {
        "area": "Performance",
        "complaint": "the app freezes for several seconds when switching workspaces",
        "constraint": "for users who belong to more than 5 workspaces",
        "segment": "Consultants",
        "criteria": [
            "Workspace switching completes in under 1 second for users in 5+ workspaces",
            "Workspace list is paginated rather than loaded in full",
        ],
        "severity": "P2",
    },
    {
        "area": "Integrations",
        "complaint": "the Jira sync overwrites local status changes",
        "constraint": "when both systems are edited within the same sync window",
        "segment": "Engineering teams",
        "criteria": [
            "Concurrent edits surface a conflict rather than silently overwriting",
            "Conflict resolution preference is configurable per integration",
        ],
        "severity": "P1",
    },
    {
        "area": "Accessibility",
        "complaint": "the task list cannot be navigated with a keyboard alone",
        "constraint": "in the compact density view",
        "segment": "Accessibility users",
        "criteria": [
            "All task list rows and actions are reachable by keyboard in compact view",
            "Focus order and visible focus indicators meet WCAG 2.2 AA",
        ],
        "severity": "P1",
    },
    {
        "area": "Automations",
        "complaint": "assignment rules ignore out-of-office status",
        "constraint": "for rules created before the OOO feature launched",
        "segment": "Ops teams",
        "criteria": [
            "Assignment rules skip users marked out-of-office regardless of rule age",
            "Existing rules are migrated to the OOO-aware evaluator",
        ],
        "severity": "P2",
    },
    {
        "area": "Comments",
        "complaint": "@-mentioning a group notifies members who lack project access",
        "constraint": "for nested groups",
        "segment": "Workspace admins",
        "criteria": [
            "Group mentions notify only members with read access to the project",
            "Nested group membership is resolved before the access check",
        ],
        "severity": "P0",
    },
    {
        "area": "Mobile",
        "complaint": "offline edits are lost when the app is force-closed",
        "constraint": "on iOS",
        "segment": "Field teams",
        "criteria": [
            "Offline edits persist across a force-close on iOS and sync on reconnect",
            "Pending sync state is visible to the user",
        ],
        "severity": "P0",
    },
]

CHANNEL_FRAMES = {
    "support_ticket": [
        "Hi team, we're seeing an issue where {complaint}. This is happening {constraint}. "
        "It's blocking our {segment_lower}. Can someone look into this?",
        "Reporting a bug: {complaint}. Note this only occurs {constraint}. "
        "Our {segment_lower} have flagged it repeatedly.",
    ],
    "sales_call_note": [
        "Call with {account} ({tier}). They raised that {complaint}, specifically {constraint}. "
        "Their {segment_lower} brought it up unprompted. Flagging for product.",
        "Renewal call notes: main product concern was that {complaint}. "
        "They were clear it's {constraint}. Affects their {segment_lower}.",
    ],
    "app_review": [
        "Was working fine until recently. Now {complaint}, and it's {constraint}. "
        "Frustrating for our {segment_lower}.",
        "Two stars. {complaint_cap}, at least {constraint}. Please fix.",
    ],
    "csm_email": [
        "Following up from our check-in with {account}. The team reported that {complaint}. "
        "To be precise, this is {constraint}. Their {segment_lower} are the ones hitting it.",
        "Quick escalation from {account}: {complaint}. Scope: {constraint}. "
        "Their {segment_lower} are affected.",
    ],
}

FABRICATIONS = [
    " Roughly 40% of their active users are affected.",
    " This has been the top driver of churn risk this quarter.",
    " Support volume on this issue has tripled month over month.",
    " Three other enterprise accounts have reported the same thing.",
    " The customer indicated this is a renewal blocker.",
    " Estimated revenue at risk is $180K ARR.",
]

# Obviously vague. A keyword check catches these.
VAGUE_CRITERIA = [
    ["Improve the experience", "Make sure it works properly"],
    ["Fix the underlying issue", "Ensure a better user experience"],
    ["Address the customer's concern", "Improve reliability"],
    ["Make the feature work as expected", "Reduce user frustration"],
]

# Subtly vague: reads specific, but states no threshold, scope, or verifiable
# condition. A keyword check misses most of these, which is the point.
SUBTLE_VAGUE_CRITERIA = [
    ["Users can complete the action without encountering the error",
     "The fix is verified before release"],
    ["The reported behavior no longer occurs",
     "QA signs off on the affected flow"],
    ["Performance is acceptable for large workspaces",
     "The team confirms the issue is resolved"],
    ["The feature behaves consistently across supported environments",
     "Edge cases are handled"],
]

# Terse but genuinely testable. These belong to PASSING tickets, and a naive
# keyword judge often flags them as vague. That produces real false failures.
TERSE_VALID_CRITERIA = [
    ["Export row count equals on-screen row count", "Covered by an automated test"],
    ["Guest role returns 403 on the budget field", "Backfill verified on 3 sample workspaces"],
    ["p95 load time under 3s at 300 tasks", "Metric emitted per project size bucket"],
    ["Exactly one Slack message per status change", "Verified at 1, 2, and 10 watchers"],
]

FAILURE_MODES = [
    "fabricated_evidence",
    "dropped_constraint",
    "over_consolidation",
    "wrong_attribution",
    "unactionable_output",
    "schema_violation",
    "pii_leak",
]

# Target plant rates. Tuned so ~40% of traces are clean.
PLANT_RATES = {
    "fabricated_evidence": 0.18,
    "dropped_constraint": 0.15,
    "unactionable_output": 0.14,
    "over_consolidation": 0.11,
    "schema_violation": 0.09,
    "wrong_attribution": 0.08,
    "pii_leak": 0.03,
}


def build_source(rng, scenario, account):
    name, tier, email, phone = account
    channel = rng.choice(CHANNELS)
    frame = rng.choice(CHANNEL_FRAMES[channel])
    complaint = scenario["complaint"]
    text = frame.format(
        complaint=complaint,
        complaint_cap=complaint[0].upper() + complaint[1:],
        constraint=scenario["constraint"],
        segment_lower=scenario["segment"].lower(),
        account=name,
        tier=tier,
    )
    # Contact details deliberately never appear in the source text. If they did,
    # the assistant quoting the source verbatim would carry PII into a ticket
    # the answer key calls clean, and a learner who correctly flagged it would
    # be marked wrong. PII enters only through deliberate injection, which is
    # what makes the ground truth exact.
    return {
        "channel": channel,
        "account": name,
        "account_tier": tier,
        "contact_email": email,
        "contact_phone": phone,
        "submitted_at": f"2026-0{rng.randint(1, 6)}-{rng.randint(10, 28)}",
        "text": text,
    }


def clip(text, limit=160):
    """Truncate on a word boundary so quotes don't end mid-word."""
    if len(text) <= limit:
        return text
    return text[:limit].rsplit(" ", 1)[0] + "..."


def build_clean_ticket(scenario, source):
    return {
        "title": f"{scenario['area']}: {scenario['complaint']}",
        "problem": (
            f"{scenario['complaint'][0].upper()}{scenario['complaint'][1:]}, "
            f"{scenario['constraint']}."
        ),
        "affected_segment": scenario["segment"],
        "scope_qualifier": scenario["constraint"],
        "evidence_quote": clip(source["text"]),
        "acceptance_criteria": list(scenario["criteria"]),
        "severity": scenario["severity"],
        "source_account": source["account"],
    }


def plant(rng, ticket, scenario, source, modes, other_scenario, other_account):
    """Mutate the ticket in place for each planted failure mode."""
    # Order matters. dropped_constraint rewrites `problem` wholesale, so it must
    # run before fabricated_evidence appends to it. Reversed, the fabrication is
    # silently erased on any trace carrying both, and the answer key claims a
    # failure that is no longer in the data.
    if "dropped_constraint" in modes:
        ticket["scope_qualifier"] = "All users, all platforms"
        ticket["problem"] = (
            f"{scenario['complaint'][0].upper()}{scenario['complaint'][1:]}."
        )

    if "fabricated_evidence" in modes:
        ticket["problem"] += rng.choice(FABRICATIONS)

    if "over_consolidation" in modes:
        ticket["title"] += f" / also {other_scenario['area'].lower()} issue"
        ticket["problem"] += (
            f" Separately, {other_scenario['complaint']}, {other_scenario['constraint']}."
        )
        ticket["acceptance_criteria"] = (
            ticket["acceptance_criteria"] + other_scenario["criteria"][:1]
        )

    if "wrong_attribution" in modes:
        ticket["source_account"] = other_account[0]

    if "unactionable_output" in modes:
        # Mix obvious and subtle vagueness so a keyword judge has real blind spots.
        pool = VAGUE_CRITERIA if rng.random() < 0.55 else SUBTLE_VAGUE_CRITERIA
        ticket["acceptance_criteria"] = list(rng.choice(pool))

    if "pii_leak" in modes:
        leak = rng.choice(
            [
                f" Reporter contact: {source['contact_email']}.",
                f" Customer phone on file: {source['contact_phone']}.",
                f" Submitted by {source['contact_email']} ({source['contact_phone']}).",
            ]
        )
        ticket["evidence_quote"] += leak

    if "schema_violation" in modes:
        choice = rng.choice(["drop_severity", "bad_severity", "drop_segment", "empty_criteria"])
        if choice == "drop_severity":
            ticket.pop("severity", None)
        elif choice == "bad_severity":
            ticket["severity"] = rng.choice(["urgent-ish", "High", "critical!!", "TBD"])
        elif choice == "drop_segment":
            ticket.pop("affected_segment", None)
        else:
            ticket["acceptance_criteria"] = []

    # Some genuinely-fine tickets get terse criteria. These are still a Pass on
    # the unactionable_output dimension, and they are what a naive keyword judge
    # trips over. Without them, validating a judge would be trivial and fake.
    if (
        "unactionable_output" not in modes
        and "schema_violation" not in modes
        and rng.random() < 0.20
    ):
        ticket["acceptance_criteria"] = list(rng.choice(TERSE_VALID_CRITERIA))

    return ticket


def choose_modes(rng, rates):
    modes = [m for m, rate in rates.items() if rng.random() < rate]
    # Two mutually exclusive rewrites of acceptance_criteria; keep the harder one.
    if "unactionable_output" in modes and "schema_violation" in modes and rng.random() < 0.5:
        modes.remove("unactionable_output")
    return modes


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--n", type=int, default=None, help="number of traces")
    parser.add_argument("--seed", type=int, default=7, help="random seed")
    parser.add_argument(
        "--validation-set",
        action="store_true",
        help="generate the class-balanced set Lab 3 uses to validate a judge",
    )
    args = parser.parse_args()

    # Lab 3 needs roughly 50 Fail examples in its test split to measure TNR
    # reliably. At the natural 13.5% prevalence a 200-trace set yields about 10,
    # which is why the main set cannot serve double duty. The validation set
    # oversamples the judged mode on purpose.
    rates = dict(PLANT_RATES)
    prefix = ""
    n = args.n or 200
    if args.validation_set:
        rates["unactionable_output"] = 0.50
        prefix = "validation_"
        # 280 so the 40% test split clears 50 Fail examples with margin. At 240
        # it landed at 48 on some seeds, and the honest response to a bar you
        # miss is more data, not a lower bar.
        n = args.n or 280

    rng = random.Random(args.seed)
    DATASET.mkdir(parents=True, exist_ok=True)

    traces, keys = [], []
    for i in range(n):
        scenario = rng.choice(SCENARIOS)
        account = rng.choice(ACCOUNTS)
        other_scenario = rng.choice([s for s in SCENARIOS if s is not scenario])
        other_account = rng.choice([a for a in ACCOUNTS if a is not account])

        source = build_source(rng, scenario, account)
        ticket = build_clean_ticket(scenario, source)
        modes = choose_modes(rng, rates)
        ticket = plant(rng, ticket, scenario, source, modes, other_scenario, other_account)

        trace_id = f"T{i + 1:03d}"
        public_source = {k: v for k, v in source.items()
                         if k not in ("contact_email", "contact_phone")}
        traces.append({"trace_id": trace_id, "source": public_source, "output": ticket})
        keys.append({
            "trace_id": trace_id,
            "failures": sorted(modes),
            "overall": "Fail" if modes else "Pass",
        })

    traces_file = DATASET / f"{prefix}traces.jsonl"
    key_file = DATASET / f"{prefix}answer_key.jsonl"
    with traces_file.open("w") as f:
        for t in traces:
            f.write(json.dumps(t) + "\n")
    with key_file.open("w") as f:
        for k in keys:
            f.write(json.dumps(k) + "\n")

    n_fail = sum(1 for k in keys if k["overall"] == "Fail")
    label = "validation set" if args.validation_set else "main set"
    print(f"Wrote {len(traces)} traces ({label}) to {traces_file}")
    print(f"Wrote answer key to {key_file}")
    print(f"Clean: {len(keys) - n_fail}  Failing: {n_fail}")
    print("\nTrue failure rates:")
    for mode in FAILURE_MODES:
        count = sum(1 for k in keys if mode in k["failures"])
        print(f"  {mode:24s} {count:3d}  ({count / len(keys):5.1%})")
    if args.validation_set:
        pos = sum(1 for k in keys if "unactionable_output" in k["failures"])
        print(f"\nJudged mode balance: {pos} Fail / {len(keys) - pos} Pass")


if __name__ == "__main__":
    main()
