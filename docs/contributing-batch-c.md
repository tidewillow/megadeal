# Community contributions

No megadeal account is required. Use `community.submission_template(deal)` to
prepare a PR body with the vendor link, full terms, expiry (or explicitly
missing), license, attribution, evidence and check date. A reviewer must confirm
the terms. Specification review is never a live-verification badge. TL0 needs
moderation. TL1/2/3 thresholds are 10/50/150 points; privileges describe the
local moderation policy, not authentication of a caller-supplied user key.

The JSON file shape is `{"version":1,"items":[]}`. `CommunityStore` atomically
writes a private local file; a reviewed GitHub branch file could replace the
transport. No remote write or git commit is implemented. Issues intake is
`intake_issue` → moderator approval → `commit_intake`. The latter records a
**local content hash**, not an invented git SHA. A deployment workflow can open
a reviewable PR, then a human can commit it. Never auto-publish an issue body.

Votes retain both histories on merge. New-account weight is 0.25, one vote per
user/item and ten per salted IP/day. Shared IPs raise review flags; household
members are not automatically banned. Local user keys are not Sybil-proof.
One weekly Hot pick is changeable until Sunday; unknown account ages need TL1.
There are no paid ranking inputs or affiliate hijacks. Visitor validity reports
are observations, not proof that a coupon works in another cart or channel.

Community-library Python examples are for browsing/copying and human review;
megadeal never imports or executes dropped contributions. Include fixture-based
validation evidence in PRs. Do not submit credentials, giveaway key sets,
copyrighted exam questions, bulk copyrighted content, or license guesses.
