# Create CI GitHub Action Workflow

In this exercise, we will create a GitHub Action workflow that will run a simple [Continuous Integration (CI)](# "Continuous Integration (CI) is the practice of merging all developers' working copies to a shared mainline several times a day")[^1] process.
[^1]: Continuous Integration (CI) is the practice of merging all developers' working copies to a shared mainline several times a day

## Prerequisites

You must have the following prerequisites in place before you can proceed with this exercise:
- Some code in your repository
- A `Dockerfile` in the root of your repository
- A `package.json` file in the root of your repository
- A `test` script in your `package.json` file
- **Note:** These files are provided in the demo repository

---

## Create Workflow File

- Add a new file
 
![add-file](https://github.com/FICO-Labs/1es-enablement-demo/assets/165851280/e0bc4a94-53e3-42b7-80a8-bc2cb47a30f0)

![create-new-file](https://github.com/FICO-Labs/1es-enablement-demo/assets/165851280/c6a31ff0-4ee9-470d-b814-df7cc766be63)

- Name the file `.github/workflows/ci.yml`
**Note:**  Adding a `/` will create a new directory, you can backspace to remove this
**Note:** The name of the file itself `ci.yml` does not matter too much, but it needs to be a yaml file, ending in `.yml` or `.yaml`
**Note:**  the **/github/workflows directory is required** and all workflows must live in here.

![name-file](https://github.com/FICO-Labs/1es-enablement-demo/assets/165851280/473913b8-7b55-46b2-9902-ba95c64aa067)


- Add the following content:

```yaml
---
name: Node.js CI

on:
  push:
    branches-ignore:
      - main

env:
  ARTIFACTORY_URL: fico-platform-development.repo.prod.us-west-2.aws.fico.com/fico/pb/cicd/github

jobs:
  build-and-run-tests:
    runs-on: [ ss-prod-dev ]

    steps:
      - name: Checkout Repository
        uses: actions/checkout@v4

      - name: Setup Node.js
        uses: actions/setup-node@v4
        with:
          node-version: '14'

      - name: Install Dependencies
        run: npm install

      - name: Run Tests
        run: npm test -- --coverage
      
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

      # Build the image
      - name: Build Image
        uses: docker/build-push-action@v5
        with:
          context: .
          file: ./Dockerfile
          load: true
          push: false
          secrets: |
            GITHUB_TOKEN=${{ secrets.GITHUB_TOKEN }}
          tags: ${{ env.ARTIFACTORY_URL }}/${{ env.ORG_NAME }}/${{ env.REPO_NAME }}:latest
    
```

<details>  

 <summary>Workflow Syntax Definitions</summary>  

 
- [name](# "Optional, The name of the workflow, displayed in the Actions tab.  If ommitted the full path of the file is used as the name and is often truncated in the browser")[^2]
- [on](# "Section that defines how a workflow is triggered")[^3]
- [push](# "Triggers a workflow when code is committed")[^4]
- [env](# "Keyword that allows you to set environment variables")[^5]
- [jobs](# "Keyword that starts the jobs section. There can be multiple jobs but all workflows will have at least one")[^6]
- [runs-on](# "Specifies which runner on which to run the job, each job can run on different runners if needed")[^7]
- [steps](# "Section that defines the actual work that needs to be accomplished.  Runs sequentially")[^8]
- [name](# "Optional, the name of the step.  Not to be confused with the id of a step")[^9]
- [uses](# "References an action to be called")[^10]
- [with](# "Specifies input parameters to actions")[^11]
- [run](# "Allows you to run command-line utilities in the shell, defaults to bash")[^12]
  
[^2]: [Optional, The name of the workflow, displayed in the Actions tab.  If ommitted the full path of the file is used as the name and is often truncated in the browser](https://docs.github.com/en/actions/using-workflows/workflow-syntax-for-github-actions#name)
[^3]: [Section that defines how a workflow is triggered](https://docs.github.com/en/actions/using-workflows/workflow-syntax-for-github-actions#on)
[^4]: [Triggers a workflow when code is committed](https://docs.github.com/en/actions/using-workflows/events-that-trigger-workflows#push)
[^5]: [Keyword that allows you to set environment variables](https://docs.github.com/en/actions/using-workflows/workflow-syntax-for-github-actions#env)
[^6]: [Keyword that starts the jobs section. There can be multiple jobs but all workflows will have at least one](https://docs.github.com/en/actions/using-workflows/workflow-syntax-for-github-actions#jobs)
[^7]: [Specifies which runner on which to run the job, each job can run on different runners if needed](https://docs.github.com/en/actions/using-workflows/workflow-syntax-for-github-actions#jobsjob_idruns-on)
[^8]: [Section that defines the actual work that needs to be accomplished.  Runs sequentially](https://docs.github.com/en/actions/using-workflows/workflow-syntax-for-github-actions#jobsjob_idsteps)
[^9]: [Optional, the name of the step.  Not to be confused with the id of a step](https://docs.github.com/en/actions/using-workflows/workflow-syntax-for-github-actions#jobsjob_idstepsname)
[^10]: [References an action to be called](https://docs.github.com/en/actions/using-workflows/workflow-syntax-for-github-actions#jobsjob_idstepsuses)
[^11]: [Specifies input parameters to actions](https://docs.github.com/en/actions/using-workflows/workflow-syntax-for-github-actions#jobsjob_idstepswith)
[^12]: [Allows you to run command-line utilities in the shell, defaults to bash](https://docs.github.com/en/actions/using-workflows/workflow-syntax-for-github-actions#jobsjob_idstepsrun)


</details>  


### Test the new CI workflow

- Create a test branch off of main
![create-test-branch](https://github.com/FICO-Labs/1es-enablement-demo/assets/165851280/c94bc6fa-b9a8-4d96-aa51-db674a5e9e96)

- Edit any file (we use the README.md as an example)

![edit-readme](https://github.com/FICO-Labs/1es-enablement-demo/assets/165851280/968b0bd1-6ae3-41ca-b0da-43543d30e3b3)
![make-chagnes](https://github.com/FICO-Labs/1es-enablement-demo/assets/165851280/dd557d3d-2054-4ff3-aae1-6dd5fee3ba4e)

- Commit the changes to trigger the CI workflow

![commit-changes-button](https://github.com/FICO-Labs/1es-enablement-demo/assets/165851280/b8523277-13d9-48e8-86d0-f6d3b0174052)
![commit-changes](https://github.com/FICO-Labs/1es-enablement-demo/assets/165851280/a3549a64-c379-4a9c-a526-8acaf4422c11)

- After the changes have been committed, open a [Pull Request (PR)](# "A pull request is a proposal to merge a set of changes from one branch to another")[^13].  Start by navigating to the Pull Request tab
[^13]: [A pull request is a proposal to merge a set of changes from one branch to another](https://docs.github.com/en/pull-requests/collaborating-with-pull-requests/proposing-changes-to-your-work-with-pull-requests/about-pull-requests)

![pull-request-navigation](https://github.com/FICO-Labs/1es-enablement-demo/assets/165851280/ddea04b1-914e-4b45-9350-c631cc990493)

- Create a new Pull Request with the green _New pull request_ button
1. If you have committed changes recently a helpful shortcut on a brown/yellow background will appear.  You can click this to create the PR in fewer steps
2. If you have not committed a change recently or you wish to open a PR on a different branch, click the _New pull request_ button, we will go this route below

![create-pr-button](https://github.com/FICO-Labs/1es-enablement-demo/assets/165851280/ed578b2f-ca9f-404c-b870-9938f4dbb740)

- Select the correct branches to merge  
The _base_ will be the branch you are merging in to, in most cases that will be your default branch (main)  
The _compare_ branch will be the branch you would like to merge from  
![configure-merge-branches](https://github.com/FICO-Labs/1es-enablement-demo/assets/165851280/ba5ba05d-df2d-4023-9253-632d4c593eba)

- Review the [diff](# "A description of the changes between the working tree and the index or another branch")[^14] and click _Create pull request_
[^14]: [A description of the changes between the working tree and the index or another branch](https://git-scm.com/docs/git-diff)

A visual diff should be displayed at the bottom, you can use this to make sure you are selecting the branch you expect

![confirm-pr](https://github.com/FICO-Labs/1es-enablement-demo/assets/165851280/7dcdebf9-cc82-48f6-82c3-a656f51dbc0b)

- Fill out the PR information
1. The title will default to the commit message.  It is good practice to write a succint title that tells people what the PR is doing at a glance
2. The body should clearly explain the changes that are being made and why.  Please include a reference to the Jira ticket that this relates to if applicable in the format "#<project>-<number>" anywhere in the body.  
For example to reference ticket 117 in the project 1ESA  would be #1ESA-117 anywhere in the body

![finalize-pr-body](https://github.com/FICO-Labs/1es-enablement-demo/assets/165851280/b6480c5b-0853-4adc-beb7-a56141d71b92)

- Finally note the _checks_ section towards the bottom of the PR  
Checks are a feature used by GitHub Actions that will display all automation that has run against the top commit in the branch.  You can use this to see your CI running.  
It will have a yellow circle icon if the check is running, a green ✔️ if it has passed or a red ❌ if it has failed  
You can click on the _Details_ hyperlink to go to the logs of the action run. 

![open-pr](https://github.com/FICO-Labs/1es-enablement-demo/assets/165851280/5c4e40c9-e3d2-4cf5-9985-3ef94cea309c)

<details>  
<summary>  
Optionally You can navigate to the Actions directly  
</summary>  

- After the changes have been committed, navigate to the GitHub Actions tab

![open-actions](https://github.com/FICO-Labs/1es-enablement-demo/assets/165851280/53e800cc-7745-4e7a-8fca-8538ef06fb01)

- Find the _workflow run_ that the commit triggered, most likely the latest
*Note:* The name of the run will be the first part of the commit message

![open-workflow-run](https://github.com/FICO-Labs/1es-enablement-demo/assets/165851280/0680a2cb-4721-4bad-bb91-150f71bfb4d1)

- Open the single job, either clicking on the job name in the left or the job icon in the center 
*Note:* GitHub Actions will display a graphical flow chart of your jobs as you add more jobs to your workflows.  In this demo, there is only one job.
![open-job](https://github.com/FICO-Labs/1es-enablement-demo/assets/165851280/970229fb-3577-463b-99fc-d5b7bddb5257)

- Look at the job details
1. Click on the right-facing carat icon to expand a _step_
2. Notice that console output and logging are listed for each step
3. Optionally take a look at the workflow file that ran
*Note:* The workflow file shown will be the file as it existed in the commit that ran.  This also means that if you choose to re-run a job, it will use the workflow as it existed in that commit.  If you need to make changes to a workflow and test them, you will need to trigger a new workflow run rather than re-running a workflow

![view-job-details](https://github.com/FICO-Labs/1es-enablement-demo/assets/165851280/ac626e66-6e48-43b0-8e18-35b6be432ee6)
</details>  

---

## Workflow File Explanation

This workflow when run will complete the following:
- On every push to the repository, except for the `main` branch this workflow will be triggered
- It will set up the correct version of Node.js
- It will install the dependencies from the `package.json` or `package-lock.json`
- It will run the tests 
- It will build the Docker image. The image will be tagged with the repository name and **No** push to FICO Artifactory.
  - We only care about being able to build the image and run the tests.
