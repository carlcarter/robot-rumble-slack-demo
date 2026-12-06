"""Scenario: the Excel export Carl promised (the DemoJam Premiere, "2 Fast 2 Fixable").

The SE story, for a room of Solution Engineers: last year the AE promised Hobbs &
Shaw an "Excel export, coming soon". At renewal, the customer will sign only if it
exists. The robot hits sign 3 (red), the Pit Crew hands it to people, and the crew
build it here, with Claude as the maker and people as the checkers.

Stage mode: Hilary posts, in the sign's alert thread or the channel,

    @Claude AI build the Excel export Carl promised Hobbs & Shaw

Beats (maker-checker, not a feature tour):
  - first pass                 -> the Apex diff: an export of every deal
  - the architect wants a scan -> on_artifacts: "it goes through the security scan"
  - "run the security scan"    -> FAILS: sharing, CRUD/FLS, every customer's discounts
  - deal desk refuses          -> on_check_fail
  - "patch it"                 -> with sharing, user mode, one customer only; PASSES
  - architect + SE lead approve-> on_patch
  - "show me the numbers"      -> the scan dashboard
  - "write the postmortem"     -> a 5-section recap canvas

The flaw is real and the numbers are real: both versions are genuine Apex, and the
scan counts are Salesforce Code Analyzer (PMD + Graph Engine) runs on them on 4 Dec
2026. The draft: 4 findings at High or above (ApexCRUDViolation, ApexFlsViolation,
DatabaseOperationsMustUseWithSharing, AvoidNonRestrictiveQueries). The patch: none.
"47 other customers" is the story's number, not a count from any org.
"""
from __future__ import annotations

SLUG = "se_renewal_export"
REPO = "carlcarter/hobbs-shaw-export"
REPO_URL = "https://github.com/carlcarter/hobbs-shaw-export"
BRANCH_PREFIX = "feat/"
STAGE_BRANCH = "feat/excel-export-carl-promised"
PR_URL = f"{REPO_URL}/pulls"

CHECK_LABEL = "security-scan"

ARTIFACTS = {"diff"}

SCAN = {
    "tool": "Salesforce Code Analyzer (PMD + Graph Engine)",
    "draft_high": 4,             # severity 1-2 findings on the first pass
    "patch_high": 0,
    "other_customers": 47,       # story number: whose discounts the first pass exported
    "tests_passed": 6,
}


_DRAFT_DIFF = r'''diff --git a/force-app/main/default/classes/HobbsShawExport.cls b/force-app/main/default/classes/HobbsShawExport.cls
new file mode 100644
--- /dev/null
+++ b/force-app/main/default/classes/HobbsShawExport.cls
@@ -0,0 +1,19 @@
+/**
+ * Excel export for Hobbs & Shaw: every deal with its discount, as CSV.
+ */
+public without sharing class HobbsShawExport {
+  @AuraEnabled
+  public static String exportCsv() {
+    List<String> rows = new List<String>{ 'Account,Deal,Seats,Discount,Amount' };
+    for (Opportunity o : [
+      SELECT Account.Name, Name, Seats__c, Discount__c, Amount
+      FROM Opportunity
+      ORDER BY Account.Name
+    ]) {
+      rows.add(
+        o.Account.Name + ',' + o.Name + ',' + o.Seats__c + ',' + o.Discount__c + ',' + o.Amount
+      );
+    }
+    return String.join(rows, '\n');
+  }
+}
'''

_PATCHED_DIFF = r'''diff --git a/force-app/main/default/classes/HobbsShawExport.cls b/force-app/main/default/classes/HobbsShawExport.cls
--- a/force-app/main/default/classes/HobbsShawExport.cls
+++ b/force-app/main/default/classes/HobbsShawExport.cls
@@ -1,19 +1,30 @@
 /**
- * Excel export for Hobbs & Shaw: every deal with its discount, as CSV.
+ * Excel export for one customer: their own deals only, as CSV, with the running
+ * user's sharing and field access. The customer is passed in, never assumed.
  */
-public without sharing class HobbsShawExport {
+public with sharing class HobbsShawExport {
   @AuraEnabled
-  public static String exportCsv() {
-    List<String> rows = new List<String>{ 'Account,Deal,Seats,Discount,Amount' };
+  public static String exportCsv(Id accountId) {
+    if (accountId == null) {
+      throw new AuraHandledException('Choose the customer to export.');
+    }
+    List<String> rows = new List<String>{ 'Deal,Seats,Discount,Amount' };
     for (Opportunity o : [
-      SELECT Account.Name, Name, Seats__c, Discount__c, Amount
+      SELECT Name, Seats__c, Discount__c, Amount
       FROM Opportunity
-      ORDER BY Account.Name
+      WHERE AccountId = :accountId
+      WITH USER_MODE
+      ORDER BY CloseDate DESC
+      LIMIT 2000
     ]) {
-      rows.add(
-        o.Account.Name + ',' + o.Name + ',' + o.Seats__c + ',' + o.Discount__c + ',' + o.Amount
-      );
+      rows.add(String.join(new List<String>{
+        csv(o.Name), String.valueOf(o.Seats__c), String.valueOf(o.Discount__c), String.valueOf(o.Amount)
+      }, ','));
     }
     return String.join(rows, '\n');
   }
+
+  private static String csv(String v) {
+    return v == null ? '' : '"' + v.replace('"', '""') + '"';
+  }
 }
'''


def base_diff() -> str:
    """First pass: an export of every Opportunity, without sharing. It works, and
    that's the problem: it exports every customer's discount to whoever clicks."""
    return _DRAFT_DIFF


def patch_diff() -> str:
    """After the scan fails: with sharing, user mode, one customer only, CSV-safe."""
    return _PATCHED_DIFF


def check_fail_report() -> str:
    s = SCAN
    return (
        ":red_circle: *Security scan — FAILED*\n"
        f"• {s['tool']}: *{s['draft_high']} findings at High or above*.\n"
        "• `without sharing`: the export ignores who's asking. "
        "`ApexCRUDViolation` and `ApexFlsViolation`: no check on Opportunity or its discount field.\n"
        "• No `WHERE`: it exports *every* customer's deals, not Hobbs & Shaw's. That's "
        f"*{s['other_customers']} other customers' discounts* in one spreadsheet.\n"
        "> It does exactly what Carl promised. That's the bug.\n"
        "Want me to patch it? `with sharing`, user mode, one customer passed in, and a "
        "limit on the rows."
    )


def check_pass_report() -> str:
    s = SCAN
    return (
        ":large_green_circle: *Security scan — clean pass*\n"
        f"• {s['tool']}: *{s['patch_high']} findings* at High or above (was {s['draft_high']}).\n"
        "• `with sharing` and `WITH USER_MODE`: the export shows a person only what they "
        "could already see.\n"
        "• One customer, passed in. CSV values quoted, so a deal name with a comma can't "
        "break a row.\n"
        f"• Tests: *{s['tests_passed']} passed*, including a user who can't see the deal.\n"
        "0 issues. Ready for review."
    )


def _dashboard_rows() -> list[tuple[str, str, str, str]]:
    s = SCAN
    return [
        ("Findings, High or above", f"{s['draft_high']}", f"*{s['patch_high']}*", ":arrow_down: all fixed"),
        ("Customers in the export", f"{s['other_customers'] + 1}", "*1*", "Hobbs & Shaw only"),
        ("Sharing", "`without`", "*`with`*", "who's asking matters"),
        ("Tests", "0", f"*{s['tests_passed']} passed*", "+6 new"),
    ]


def dashboard_blocks() -> list[dict]:
    rows = "\n".join(
        f"• *{label}*  `{before}` → {after}   _{delta}_"
        for (label, before, after, delta) in _dashboard_rows()
    )
    return [
        {"type": "header", "text": {"type": "plain_text", "text": "The Excel export: before → after"}},
        {"type": "divider"},
        {"type": "section", "text": {"type": "mrkdwn", "text": rows}},
        {"type": "context", "elements": [
            {"type": "mrkdwn", "text": f"{SCAN['tool']} · `{REPO}` · scoped to channel members"},
        ]},
    ]


def recap_canvas() -> str:
    s = SCAN
    return "\n\n".join([
        "## 1 · What happened",
        "Last year the AE promised Hobbs & Shaw an \"Excel export. Coming soon.\" It wasn't "
        "on any roadmap. At renewal, they'll sign only if it exists. The Pit Crew agent "
        "read the order, found the promise, and by design left building it to people.",

        "## 2 · Who was involved",
        "The SE lead raised it, the solution architect asked for the security scan, the deal "
        "desk refused the first pass, and the coding agent wrote both versions and the tests. "
        "People and an agent, one thread, one renewal.",

        "## 3 · Caught in review",
        f"The first pass exported every deal, without sharing: {s['other_customers']} other "
        f"customers' discounts. The scan flagged {s['draft_high']} findings at High or above. "
        "Nothing reached the customer, because nothing ships without a scan and a sign-off.",

        "## 4 · What shipped",
        f"With sharing, user mode, one customer passed in, CSV-safe. Findings "
        f"`{s['draft_high']}` → *{s['patch_high']}*. *{s['tests_passed']}* tests passing.",

        "## 5 · Follow-ups",
        "Put the scan in CI, so an export can't merge without it. And a new rule for the AE: "
        "\"coming soon\" needs a date, an owner, and a ticket.",
    ])


def provenance() -> dict[str, str]:
    return {
        "first_pass_everything": (
            "The first pass exported every Opportunity because the ask was \"the Excel export "
            "Carl promised\", with no customer or user named. It works. Whether it should "
            "show every customer to everyone was a question for the scan."
        ),
        "with_sharing": (
            "without sharing ran the query as the system, so anyone who could call it saw every "
            "deal. with sharing and WITH USER_MODE make it respect the person's own access."
        ),
        "one_customer": (
            "The customer is passed in, never assumed, and the query filters on it. The export "
            "is for Hobbs & Shaw, not a dump of the pipeline."
        ),
        "csv_quoting": (
            "A deal name with a comma or a quote would have broken the row. Values are quoted "
            "and quotes doubled, as CSV expects."
        ),
        "who_approves": (
            "Priya, the solution architect, reviews the code. Hilary, the SE lead, signs it "
            "off. Carl approves discounts, inside the limit. Not code."
        ),
    }


def render_provenance() -> str:
    lines = [
        "Decisions on this export and why (use these if asked to explain your choices). "
        "Only explain a decision once it has happened in the channel: before the scan fails, "
        "talk about the first pass only.",
    ]
    for key, why in provenance().items():
        lines.append(f"- {key}: {why}")
    return "\n".join(lines)


_P = provenance()
SCRIPTED_REPLIES = {
    "open": (
        "On it. First pass: an Apex export, `HobbsShawExport.exportCsv()`, that returns "
        f"every deal with its seats and discount as CSV. It's on `{STAGE_BRANCH}`. Priya, "
        "it's ready for your scan before it goes anywhere near Hobbs & Shaw."
    ),
    "answers": [
        (("sharing", "user mode", "who can see"), _P["with_sharing"]),
        (("one customer", "every customer", "filter", "where clause"), _P["one_customer"]),
        (("comma", "quote", "csv"), _P["csv_quoting"]),
        (("first pass", "why did you export"), _P["first_pass_everything"]),
        (("can i approve", "carl approve", "who approves", "sign off", "review"), _P["who_approves"]),
        (("deploy", "ship", "merge", "production"), (
            "Not by me. It sits on a branch until Priya's review and Hilary's sign-off. "
            "Then a person merges it."
        )),
        (("payroll",), "Great question. Let's take it offline."),
    ],
    "fallback": (
        "That's outside what I've got for this run. I can run the security scan, patch it, "
        "show the numbers or write the postmortem."
    ),
}


_THINKING = {
    "open": "Reading last year's order and the promise in its notes…",
    "check": "Running Salesforce Code Analyzer over HobbsShawExport.cls…",
    "patch": "Adding sharing, user mode and a customer filter, and writing the tests…",
    "metrics": "Pulling the scan results, before and after…",
    "recap": "Writing it up: the promise, the scan, what shipped…",
}


def thinking_line(action: str) -> str:
    return _THINKING.get(action, "Working on it…")


PARTICIPANTS = [
    {"name": "Priya Nair", "email_stem": "priya_nair", "role": "Solution architect (code reviewer)"},
    {"name": "Deal Desk", "email_stem": "deal_desk", "role": "Deal desk (back on Monday)"},
]


def participant_beats() -> list[dict]:
    s = SCAN
    return [
        {"name": "Priya Nair", "phase": "arrival",
         "text": "Fine. But it goes through the security scan before it goes near a customer."},
        {"name": "Priya Nair", "phase": "on_artifacts",
         "text": ("`without sharing`, and no `WHERE`? Not approving that blind. "
                  "Run the security scan first.")},
        {"name": "Deal Desk", "phase": "on_check_fail",
         "text": (f"Absolutely not. That's {s['other_customers']} other customers' discounts "
                  "in one spreadsheet. We're back on Monday, and so is this.")},
        {"name": "Priya Nair", "phase": "on_check_fail",
         "text": "With sharing, user mode, one customer passed in. Then scan it again."},
        {"name": "Priya Nair", "phase": "on_patch",
         "text": ":white_check_mark: Approved. One customer, their own access, and the tests cover it."},
        {"name": "Priya Nair", "phase": "on_check_pass",
         "text": "Still clean. Good."},
        {"name": "Deal Desk", "phase": "on_recap",
         "text": "Noted. And \"coming soon\" now needs a date."},
    ]
