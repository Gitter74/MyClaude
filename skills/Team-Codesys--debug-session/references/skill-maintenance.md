# Keeping this skill (and the others) right

Watch for moments where the session does something **differently from this skill** or something the
skill doesn't cover — a new step, a better layout, a rule the user states, a pattern that repeats.
At a natural moment (not mid-task), say what you noticed and ask whether to update this skill, the
framework skill, or the coding skills.

**Skills get the generic lesson only; the project keeps the facts.** Every session runs in one customer's
project, so this is where project data leaks into skills. Before proposing a skill change:
- **Write the project version first**, in `00_ProjectRules.md`, `MachineDoc\` or the investigation — with all
  the names, versions and numbers. Nothing is lost by keeping the skill generic.
- **Then strip it for the skill:** no customer, project, machine or unit names, no versions, IP addresses or
  ports, no measured values, no customer requirements, no paths into a debug folder. Examples use neutral
  names (`U1_PNP`, `FB_EQ_Xyz`).
- **Test: does it hold in a project I have never seen?** If unsure — a customer rule, one machine's habit, one
  template version's quirk — it stays in the project, marked *skill candidate*, until a second project
  confirms it.
- Show the user the exact generic text you propose for the skill, not only the lesson.
