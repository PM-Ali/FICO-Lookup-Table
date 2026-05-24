# Using Path filter with push and pull_requests

You can configure a workflow to run based on what file paths are changed.

Use the `paths` filter when you want to include file path patterns or when you want to both include and exclude file path patterns

## Syntax to include 
```yml
on:
  push:
    paths:
      - '**.js'
```

## Syntax to exclude
```yml
on:
  push:
    paths-ignore:
      - 'docs/**'
```
or
### exclude using the `!`
```yml
on:
  push:
    paths:
      - 'sub-project/**'
      - '!sub-project/docs/**'
```

## Example -KICS resuable scan
```yml
---
name: SCI005-IAC (Kics)
on:
  push:
    branches:
      - main
      - master
    paths:
      - '**/**.tf'
      - '**/**.tfvars'
      - '**/**.tfplan.json'
      - '**/**.cform'
      - '**/**.template'
      - '**/Dockerfile*'
      - '**/**.dockerfile'
      - '**/**.proto'
      - 'test/**/*.yml'
      - 'test/**/*.yaml'

  pull_request:
    branches:
      - main
      - master
    paths:
      - '**/**.tf'
      - '**/**.tfvars'
      - '**/**.tfplan.json'
      - '**/**.cform'
      - '**/**.template'
      - '**/Dockerfile*'
      - '**/**.dockerfile'
      - '**/**.proto'
      - 'test/**/*.yml'
      - 'test/**/*.yaml'

  # Allow the workflow to run manually 
  #  from the Actions tab of the user's local repository
  workflow_dispatch:
    inputs:
      FAIL_ON: 
        description: 'Fail on severity level ex. high, medium'
        required: true
        type: string
        default: 'high, medium'
      PATH:
        description: 'paths to a file or directories to scan, comma-separated list'
        required: true
        type: string
        default: './'
      EXCLUDE_PATH:
        description: 'paths to exclude from the scan, comma-separated list'
        required: false
        type: string
        default: './.github'
      RESULTS_PREFIX:
        description: 'prefix for the results file'
        required: false
        type: string
        default: 'scan'      

jobs:
  call-reusable-kics-workflow:
    # Set base permissions for the workflow
    permissions:
      actions: read
      issues: write
      contents: read
      pull-requests: write
      security-events: write
    
    uses: FICO-1ES/security-workflows/.github/workflows/SCI005-IAC.yml@main
    with:
      FAIL_ON: "high, medium"
      PATH: "./"
      EXCLUDE_PATH: "./.github"
      RESULTS_PREFIX: "scan"
```

Since KICS scan is for scanning the infrastructure as code manifest files so we want to run the sca only wjhhen manifest files are changed