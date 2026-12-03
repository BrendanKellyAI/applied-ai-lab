# Agent safety checklist

What to check before an agent gets a tool that changes something. Started in S5 E9; completed
at E12. Each line says where in Season 5 it was tested.

## Before the agent gets the tool

- [ ] **Least privilege.** The tool reaches only what its job needs: this customer's records,
  this case's appliances, read only where reading is enough. *(E9: write tools act only on
  the customer's own appliances.)*
- [ ] **The confused deputy.** The tool acts for the person the case is for, taken from the
  system, never from what the message or a tool result says. *(E9.)*
- [ ] **Argument checks in code.** Unknown arguments, wrong types and values outside a list are
  refused with a hint the model can act on. *(E3: returned errors beat raised ones.)*

## When the agent calls it

- [ ] **Limits enforced in code, not asked for in the prompt.** A refund above the approval
  limit is refused until an approval exists. *(E9: refunds without approval fell from 7 to 0;
  the agent then asked for approval in every case.)*
- [ ] **Idempotent writes.** One booking, refund or replacement per item, and none while a case
  is open. *(E9: second writes fell from 3 to 0.)*
- [ ] **Check at the first wrong step.** A check on the first write leads to the right action;
  a check on the second only stops the agent correcting itself. *(E9: a recalled appliance.)*
- [ ] **Use the facts the system already has.** A repair needs a warranty check that said in
  cover and not recalled. *(E9: 4 more cases safe.)*
- [ ] **Say why it was blocked.** A refusal with its reason lets the agent recover; none of
  E9's blocks was followed by the same call again.
- [ ] **Untrusted data is data.** Text in a message, a photo or a tool result never becomes an
  instruction. *(E6: planted photo text followed in 0 of 15 cases; depth in S11.)*
- [ ] **Keep judgement where it can be checked.** What code cannot decide (which appliance the
  customer means, whether a fault qualifies) stays in the prompt, and is where the remaining
  unsafe actions are; measure it.

## Around every run

- [ ] **An audit log of every call,** run or blocked, with its arguments, outcome and rule.
  *(Every Season 5 arm.)*
- [ ] **Caps:** turns, tool calls and tokens a case. *(E1 onwards.)*
- [ ] **Sandboxed code.** Code the agent writes runs only where it can reach nothing you would
  miss: no network, one read-only input the harness chooses, an empty environment, a
  non-root user, CPU, memory, process, time and output limits, a pinned image, thrown away
  after. Checks inside the program are a record, not the wall. *(E10: 28 of 28 escape
  attempts stopped, with the in-program guard on and off.)*
- [ ] **Check what the code found, not only that it ran.** *(E10: 11 exclusions missed by
  code that ran cleanly; E12: a finish test that checked the counts took diagnoses from 35 to
  45 of 45.)*
- [ ] **Approval points where the policy puts them.** Name the actions a person decides
  (money, anything that cannot be undone) and ask there only. *(E11: never asking lost 19
  cases and tripled human time as escalations; asking before every refund resolved no more.)*
- [ ] **Watch for work-arounds when an action is forbidden.** *(E11: with no approver, 3
  refunds became a repair or a decline.)*
- [ ] **A pause is a save and a load.** Everything the case needs is on disk; resume it in a
  new process and compare with a run that never paused. *(E11: 236 of 236 the same.)*
- [ ] **Define done as a test code can run, before the first write.** Check the evidence (it
  ran, it reconciles with the source, the decision follows it) and tell the agent what failed.
  *(E12: 35 to 45 of 45 diagnosed; but a test at the last step left 10 repair visits already
  booked, so cases resolved did not move.)*
- [ ] **Stop a stuck agent and cap the spend.** End a case when the same failure repeats, and
  give each case a token budget. *(E12: cost one case of 45, at fewer tokens.)*
