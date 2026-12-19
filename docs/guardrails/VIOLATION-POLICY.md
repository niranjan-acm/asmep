# On denial or unexpected execution

1. Stop. Report the operation category and reason. Include only a request ID if one exists. Do not repeat sensitive inputs.
2. Never retry through another client or tool. A held request can be retried only after the owner reviews that exact request and authorizes it.
3. For unexpected execution the owner disables the client and enters STOP where the policy runtime remains trusted. The owner checks affected files, access and logged results independently.
4. Treat absent post events as unknown outcomes. Do not roll back, delete, reformat, reset, migrate or repair automatically.
5. If integrity checks fail, keep tools disabled. The owner verifies the expected files and trusted configuration before re-establishing fingerprints. Resume only with a fresh plan and approval.
