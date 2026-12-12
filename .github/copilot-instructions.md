# Copilot Instructions

## Project Guidelines
- Data ownership contract: the Physics Engine produces only D-02 (ephemeris table). The Environment Model produces D-04 (link state), D-06 (satellite-perceived event log), and D-09 (ground-truth event log); these may currently be structured dummy constants in EnvironmentModelDummy. RunRegistry communicates runId and unchanged D-01 to RunFolderManager when creating a Run Data Store folder. Backend Controls' terminal interface must clearly expose optional Run Data Store commands (`list`, `read <runId>`, `startanalysis <runId>`) at startup.