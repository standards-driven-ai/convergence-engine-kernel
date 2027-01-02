# A test-result: the result of a test our engines' agents or members ran where no documentation says how a tool behaves, a vendor's tool included, whoever relays the result (guideline:sourcing-and-citation § Where No Documentation Says, Test), kept as a source and cited as one.
# Where it came from, in `obtained_from`: the setting the test ran in (a scratch repository, a fresh clone, a sandbox), described without naming a person, a workspace or a machine.
# The text after the title: the outcome observed, as observed: what the tool printed, its exit status, the files it changed.
tested_on: $tested_on
system_under_test: $system_under_test_yaml
system_under_test_version: $system_under_test_version_yaml
test_steps: $test_steps_yaml
# tested_on: the day the test ran, no later than the day the source is saved
# system_under_test: the tool or system tested, by the name its owner gives it; system_under_test_version: its version, as it reports it
# test_steps: the steps, in order, enough to repeat them on one line
