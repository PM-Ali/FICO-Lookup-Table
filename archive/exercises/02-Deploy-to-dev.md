# Deploy to DEV

In this exercise, you will deploy the application to the **DEV** environment.

## Prerequisites

You must have the following prerequisites in place before you can proceed with this exercise:
- The application has been built and tested successfully
- Code has been pushed successfully to the main branch

## Create Workflow File  
- Create a new file similar to how we did it in the last exercise  
![add-new-file](https://github.com/FICO-Labs/1es-enablement-demo/assets/165851280/306e503c-5fb0-40d2-b07e-aa6ade96c67f)

- Add the following content to the new file with the name `.github/workflows/deploy-dev.yml`  
![commit-button](https://github.com/FICO-Labs/1es-enablement-demo/assets/165851280/cc176638-f16a-4df4-a28e-d32f5d19b4ce)


```yaml
---
name: CD - DEV

on:
  push:
    branches:
      - main

env:
  ENV_NAME: dev

jobs:
  deploy-image:
    name: Build Image and Publish to JFrog
    runs-on: ss-prod-dev
    environment: dev
    permissions:
      contents: read
      deployments: write
      issues: write
      packages: write
      actions: write
    timeout-minutes: 60
    steps:
      # Checkout the code
      - name: Checkout Code
        uses: actions/checkout@v4

      # Login to artifactory
      - name: Login to Artifactory
        uses: docker/login-action@v3
        with:
          registry: fico-platform-development.repo.prod.us-west-2.aws.fico.com
          username: ${{ vars.SVC_PROGRAMBLUE_JFROG_USERNAME }}
          password: ${{ secrets.SVC_PROGRAMBLUE_JFROG_TOKEN }}
      
      # Set the ORG_NAME and REPO_NAME environment variables
      - name: Set Org name and Repo name to lowercase
        run: |
          # Convert the ORG_NAME to lowercase
          ORG_NAME=$(echo "${GITHUB_REPOSITORY}" | cut -d'/' -f1 | cut -d'"' -f2 | tr '[:upper:]' '[:lower:]')
          # Convert the REPO_NAME to lowercase
          REPO_NAME=$(echo "${GITHUB_REPOSITORY}" | cut -d'/' -f2 | cut -d'"' -f1 | tr '[:upper:]' '[:lower:]')
          # Set the ORG_NAME and REPO_NAME environment variables
          echo "ORG_NAME=${ORG_NAME}" >> "${GITHUB_ENV}"
          echo "REPO_NAME=${REPO_NAME}" >> "${GITHUB_ENV}"

      # Set up Docker Build context
      - name: Set up Docker Context for Buildx
        id: buildx-context
        run: |
          docker context create builder

      # Set up Docker Buildx
      - name: Set up Docker Buildx
        id: buildx
        uses: docker/setup-buildx-action@v3
        with:
          endpoint: builder

      # Build and Push the Image
      - name: Build and Push Image
        uses: docker/build-push-action@v5
        with:
          context: .
          file: ./Dockerfile
          load: false
          push: true
          secrets: |
            GITHUB_TOKEN=${{ secrets.GITHUB_TOKEN }}
          tags: |
           fico-platform-development.repo.prod.us-west-2.aws.fico.com/fico/pb/cicd/github/${{ env.ORG_NAME }}/${{ env.REPO_NAME }}:latest

  # Test the built image
  test-suite:
    name: Test Suite
    runs-on: ss-prod-dev
    needs: [ deploy-image ]
    environment: dev
    steps:
      # Run Functional Tests
      - name: Run Functional Tests
        run: |
          echo "Running Functional Tests"
          #echo "Functional Tests Failed"
          #exit 1
      
      # Run Capability Tests
      - name: Run Capability Tests
        run: |
          echo "Running Capability Tests"
          #echo "Capability Tests Passed"

  helm-deploy-dev:
    permissions:
      id-token: write
      contents: read
    name: 1ES Enablement Demo - Helm Deploy - DEV
    needs: [ deploy-image, test-suite ]
    uses: FICO-Labs/shared-workflows/.github/workflows/helm.yml@main
    secrets: inherit
    with:
      NAMESPACE: fico-1es-enablement
      AWS_ENVIRONMENT: dev
      ENV_NAME: dev
      HELM_COMMAND: upgrade
      HELM_RELEASE: 1es-enablement-demo-helm-release
      HELM_PATH: helm-charts
      HELM_VALUES: values.yaml
      HELM_PARAMS: "--set global.image.tag=latest"
    
  notify:
    name: Notify
    runs-on: ss-prod-dev
    needs: [ deploy-image, test-suite, helm-deploy-dev ]
    steps:
      # Create Issue on Failure
      - name: Create Issue on Failure
        uses: actions/github-script@v7
        if: failure()
        with:
          github-token: ${{secrets.GITHUB_TOKEN}}
          script: |
            const create = await github.rest.issues.create({
              owner: context.repo.owner,
              repo: context.repo.repo,
              title: "Failed to deploy to dev environment",
              body: "Automation has failed us!\nMore information can be found at:\n - ${{ github.server_url }}/${{ github.repository }}/actions/runs/${{ github.run_id }}",
              assignees: [
                "lucasgravley_fico"
              ]
            })
      
      # # Create Jira Defect on Failure, you will need to create a jira.yml file, instructions located in 03.02-adding-jira.md
      # - name: Create Jira issue
      #   if: failure()
      #   id: create-jira-issue
      #   uses: FICO-Labs/actions-atljira@v1
      #   with:
      #     summary: Build failed to deploy to ${{ env.ENV_NAME }}, please investigate
      #     project: F1ES
      #     issue-type: Defect
      #     server-url: ${{ vars.JIRA_SERVER_URL }}
      #     api-token: ${{ secrets.JIRA_API_TOKEN }}
      #   env:
      #     GITHUB_TOKEN: ${{ secrets.GITHUB_TOKEN }}
          
      # # Get the issue key
      # - name: Get the issue key
      #   if: failure()
      #   run: echo ${{ steps.create-jira-issue.outputs.issue-key }}
```
<details>  

 <summary>New Workflow Syntax Definitions</summary>  

 
- [---](# "Optional, This is called a yaml Frontmatter.  It is not needed, but valid syntax")[^2]
- [environment](# "This refers to a GitHub environment in which this will run.  Don't confuse it with the env, which defines environment variables")[^3]
- [permissions](# "This block determines the permissions of the GITHUB_TOKEN, note that no matter  what is configured in this section, the built-in GITHUB_TOKEN will only ever have access to the Repository in which the workflow is running")[^4]
- [timeout-minutes](# "The maximum number of minutes that the workflow is allowed to run, it will get cancelled if it continues to run longer than this period")[^5]
- [vars](# "vars are variables that you configure at the Environment, Repository, or Organization.  They will be visible in the Actions logs so they must NOT contain any secret information")[^6]
- [secrets](# "Like vars, secrets are variables that you configure and use in your workflows.  Unlike vars they will be obfuscated in the logs, so these are where you would store secret information safely")[^7]
- [needs](# "Needs allows you to make a job dependent on one or more other jobs. Without needs jobs run in parallel")[^8]  
  
[^2]: [Optional, This is called a yaml Frontmatter.  It is not needed, but valid syntax](https://assemble.io/docs/YAML-front-matter.html)
[^3]: [This refers to a GitHub environment in which this will run.  Don't confuse it with the env, which defines environment variables]([https://docs.github.com/en/actions/using-workflows/workflow-syntax-for-github-actions#on](https://docs.github.com/en/actions/using-workflows/workflow-syntax-for-github-actions#jobsjob_idenvironment))
[^4]: [This block determines the permissions of the GITHUB_TOKEN, note that no matter  what is configured in this section, the built-in GITHUB_TOKEN will only ever have access to the Repository in which the workflow is running](https://docs.github.com/en/actions/using-workflows/workflow-syntax-for-github-actions#permissions)
[^5]: [The maximum number of minutes that the workflow is allowed to run, it will get cancelled if it continues to run longer than this period](https://docs.github.com/en/actions/using-workflows/workflow-syntax-for-github-actions#jobsjob_idstepstimeout-minutes)
[^6]: [vars are variables that you configure at the Environment, Repository, or Organization.  They will be visible in the Actions logs so they must NOT contain any secret information](https://docs.github.com/en/actions/learn-github-actions/contexts#vars-context)
[^7]: [Like vars, secrets are variables that you configure and use in your workflows.  Unlike vars they will be obfuscated in the logs, so these are where you would store secret information safely](https://docs.github.com/en/actions/learn-github-actions/contexts#secrets-context)
[^8]: [Needs allows you to make a job dependent on one or more other jobs. Without needs jobs run in parallel](https://docs.github.com/en/actions/using-workflows/workflow-syntax-for-github-actions#jobsjob_idneeds)


</details>  

- Commit the file changes as before

![commit](https://github.com/FICO-Labs/1es-enablement-demo/assets/165851280/01b60454-ef2d-490a-bb34-dccde1fd0748)

## Test the new workflow
- The workflow is triggered by a push to the default branch so we will make a test change as before
![create-branch](https://github.com/FICO-Labs/1es-enablement-demo/assets/165851280/85eaf433-a162-43df-9339-297e7378fcf6)
![create-change](https://github.com/FICO-Labs/1es-enablement-demo/assets/165851280/6ccf9180-aa18-4929-957e-5ab68dabf371)
![commit-change](https://github.com/FICO-Labs/1es-enablement-demo/assets/165851280/131022dc-efb3-400b-964e-dfd84e12e770)


- Create a new PR as before
![create-pr](https://github.com/FICO-Labs/1es-enablement-demo/assets/165851280/58ff7067-257b-4247-8dde-52ff346575df)
![create-pr-2](https://github.com/FICO-Labs/1es-enablement-demo/assets/165851280/d8ba13b6-db4d-4c95-ae9e-a709ec3cf284)
![wait-for-actions](https://github.com/FICO-Labs/1es-enablement-demo/assets/165851280/09b44173-2671-4cca-ad3a-f96893eca0a7)

- Merge the PR  
Merge your PR by clicking the _Merge pull request_ button  
**Note:** Once you have [branch protections](# "Branch Protections can be used to enforce reviews and other protections upon a merge")[^9] enabled you will need to have one or more approvals before merging, we can ignore for now  
**Note:** It is usually good practice to _Delete branch_ after you merge, you can always restore it from the branch menu later
  
[^9]: [Branch Protections can be used to enforce reviews and other protections upon a merge](https://docs.github.com/en/repositories/configuring-branches-and-merges-in-your-repository/managing-protected-branches/about-protected-branches)


  
![merge-pr](https://github.com/FICO-Labs/1es-enablement-demo/assets/165851280/7524292b-3673-40c8-bbaa-d4b89031a5a0)
![delete-branch](https://github.com/FICO-Labs/1es-enablement-demo/assets/165851280/e15bbbf4-cd6f-445b-8488-eca305ccce5f)

- View Deployment Details in the Actions tab  
![view-deploy](https://github.com/FICO-Labs/1es-enablement-demo/assets/165851280/a5c68955-f9a1-4c9d-b44a-c2734d8da85b)


## Workflow File Explanation

This workflow will automatically deploy the application to the **DEV** environment when code is pushed to the main branch. The workflow consists of the following steps:
- Checkout the code from the main branch
- Login to JFrog Artifactory
- Set the ORG_NAME and REPO_NAME environment variables
  - Docker registry only likes lowercase names
- Set up the Docker Build context
- Build and push the Docker image to JFrog Artifactory
- Run the Functional and Capability tests
- Deploy the application to the **DEV** environment using Helm
- Notify the team in case of a failure
