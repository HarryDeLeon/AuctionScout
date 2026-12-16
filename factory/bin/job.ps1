# The only writer of job.json. The gate, route and other scripts read it.
# This script is run by the orchestrator to create a new job from an issue.
Write-Host "factory/bin/job: creating new job"