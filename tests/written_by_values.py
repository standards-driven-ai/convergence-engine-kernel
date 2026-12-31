"""What made a document, for the tests that create one directly rather than through `engine-document`."""

from convergence_engine_kernel.documents.written_by import DefinitionCitation, MadeByAgent, MadeByMember

ENGINE = "0f63a40f-56d9-494f-82af-fbef5e8bc1bb"
MEMBER = "d34b098e-07cd-4331-9010-6bf509f0f0dc"
ENGINE_LEAD_UUID = "945d12dd-eac2-4201-bdf7-7b4642cb93d1"
MADE_BY_MEMBER = MadeByMember(None, MEMBER)
MADE_BY_ENGINE_LEAD = MadeByAgent(
    ENGINE, DefinitionCitation(ENGINE_LEAD_UUID, "Engine Lead", "v1"), "claude-opus-5-5", "claude-code", "high"
)
