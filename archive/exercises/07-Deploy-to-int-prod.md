# Deploy to INT-PROD

In this exercise, you will deploy the application to the **INT-PROD** environment.

## Prerequisites

You must have the following prerequisites in place before you can proceed with this exercise:
- Code has been pushed successfully to the main branch
- The application has been built and tested successfully in `dev`
- The application has been deployed successfully to the **DEV** environment
- The application has been deployed successfully to the **INT** environment
- The application has been tested successfully in the **INT** environment


## Create Workflow File

Create a new file in the `.github/workflows` folder called `deploy-int-prod.yml` and add the following content:

```yaml
---
name: CD - INT-PROD

on:
  workflow_dispatch:

env:
  ENV_NAME: int-prod

jobs:
  Validate-Environment:
    name: Validate Environment
    runs-on: ss-prod-dev
    steps:
      # Validate the code deployed to int is the same as the code we are deploying to production
      - name: Validate INT environment have the same commit sha
        uses: actions/github-script@v6
        env:
          LOWER_ENV_NAME: int
          HIGHER_ENV_NAME: int-prod
        with:
          github-token: ${{secrets.GITHUB_TOKEN}}
          script: |
            // log the environment names, commit sha, and repository name
            console.log("Lower Environment Name: " + process.env.LOWER_ENV_NAME)
            console.log("Higher Environment Name: " + process.env.HIGHER_ENV_NAME)
            console.log("Commit SHA: " + context.sha)
            console.log("Organization Name: " + context.repo.owner)
            console.log("Repository Name: " + context.repo.repo)
  
            // Get the deployments of the lower environment name
            const { data: deployments } = await github.rest.repos.listDeployments({
              owner: context.repo.owner,
              repo: context.repo.repo,
              environment: process.env.LOWER_ENV_NAME,
              per_page: 1
            })
  
            // If no deployments are found, throw an error
            if (deployments.length === 0) {
              throw new Error("No deployments found for " + process.env.LOWER_ENV_NAME)
            } else {
              console.log("Deployments found for " + process.env.LOWER_ENV_NAME)
              // Log the deployment object
              console.log("Deployment Object:")
              console.log(deployments[0])
            }
            
            // Get the statuses of the lower environment name
            const { data: statuses } = await github.rest.repos.listDeploymentStatuses({
              owner: context.repo.owner,
              repo: context.repo.repo,
              deployment_id: deployments[0].id,
              per_page: 1
            })
            
            // If no statuses are found, throw an error
            if (statuses.length === 0) {
              throw new Error("No statuses found for " + process.env.LOWER_ENV_NAME)
            } else {
              console.log("Statuses found for " + process.env.LOWER_ENV_NAME)
              // Log the status object
              console.log("Status Object:")
              console.log(statuses[0])
            }
  
            //Check the status of the deployment and validate whether it was successful or inactive
            // Will be inactive as we are inside the run and it has not finished yet
            if (statuses[0].state !== "success" || statuses[0].state !== "inactive") {
              throw new Error("Previous "  + process.env.LOWER_ENV_NAME + "deployment was NOT successful, we can NOT deploy to higher environment until it is successful")
            } else {
              console.log("Previous "  + process.env.LOWER_ENV_NAME + "deployment was successful")
            }
  
            // Get the commit sha of the lower environment name
            const lower_env_sha = deployments[0].sha
            
            // Get the sha of the current workflow run
            const higher_env_sha = context.sha

            // Log the commit sha of the environments
            console.log("Lower Environment SHA: " + lower_env_sha)
            console.log("Higher Environment SHA: " + higher_env_sha)
            
            // If the commit sha of the lower environment name is not the same as the commit sha of the current workflow run, throw an error
            if (lower_env_sha !== higher_env_sha) {
              throw new Error("The code deployed to " + process.env.LOWER_ENV_NAME + " SHA:[ " + lower_env_sha  + " ] is not the same as the code we are deploying to " + process.env.HIGHER_ENV_NAME + " SHA:[ " + higher_env_sha + " ]. Please deploy the same code to " + process.env.LOWER_ENV_NAME + " before deploying to " + process.env.HIGHER_ENV_NAME)
            } else {
              console.log("The code deployed to " + process.env.LOWER_ENV_NAME + " SHA:[ " + lower_env_sha  + " ] is the same as the code we are deploying to " + process.env.HIGHER_ENV_NAME + " SHA:[ " + higher_env_sha + " ]")
            }
  
  deploy-image:
    name: Build Image and Publish to JFrog
    runs-on: ss-prod-dev
    needs: [ Validate-Environment ]
    environment: int-prod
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
    environment: int-prod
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

  helm-deploy-int-prod:
    permissions:
      id-token: write
      contents: read
    name: 1ES Enablement Demo - Helm Deploy - int-prod
    needs: [ Validate-Environment, deploy-image, test-suite ]
    uses: FICO-Labs/shared-workflows/.github/workflows/helm.yml@main
    secrets: inherit
    with:
      NAMESPACE: fico-1es-enablement
      AWS_ENVIRONMENT: int-prod
      ENV_NAME: int-prod
      HELM_COMMAND: upgrade
      HELM_RELEASE: 1es-enablement-demo-helm-release
      HELM_PATH: helm-charts
      HELM_VALUES: values-int-prod.yaml
      HELM_PARAMS: "--set global.image.tag=${{github.sha}}"
    
  notify:
    name: Notify
    runs-on: ss-prod-dev
    needs: [ deploy-image, test-suite, helm-deploy-int ]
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
              title: "Failed to deploy to int environment",
              body: "Automation has failed us!\nMore information can be found at:\n - ${{ github.server_url }}/${{ github.repository }}/actions/runs/${{ github.run_id }}",
              assignees: [
                "lucasgravley_fico"
              ]
            })
      
      # Create Jira Defect on Failure
      - name: Create Jira issue
        if: failure()
        id: create-jira-issue
        uses: FICO-Labs/actions-atljira@v1
        with:
          summary: Build failed to deploy to ${{ env.ENV_NAME }}, please investigate
          project: F1ES
          issue-type: Defect
          server-url: ${{ vars.JIRA_SERVER_URL }}
          api-token: ${{ secrets.JIRA_API_TOKEN }}
        env:
          GITHUB_TOKEN: ${{ secrets.GITHUB_TOKEN }}
          
      # Get the issue key
      - name: Get the issue key
        if: failure()
        run: echo ${{ steps.create-jira-issue.outputs.issue-key }}
```

## Workflow File Explanation

This workflow will automatically deploy the application to the **INT-PROD** environment when a user manually triggers the workflow to run. The workflow consists of the following steps:
- Validate the code deployed to **INT** is the same as the code we are deploying to **INT-PROD**
- Validate the code deployed to **INT** was successful
- Checkout the code from the main branch
- Login to JFrog Artifactory
- Set the ORG_NAME and REPO_NAME environment variables
  - Docker registry only likes lowercase names
- Set up the Docker Build context
- Build and push the Docker image to JFrog Artifactory
- Run any and all testing that needs to be completed for **INT-PROD**
- Deploy the application to the **INT-PROD** environment using Helm
- Notify the team in case of a failure
- Create a Jira issue in case of a failure
