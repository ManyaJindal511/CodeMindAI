import re
import os
import shutil
import zipfile
import tempfile
import httpx
from pathlib import Path
from fastapi import HTTPException

GITHUB_URL_REGEX = re.compile(
    r"^https?://(?:www\.)?github\.com/([a-zA-Z0-9_.-]+)/([a-zA-Z0-9_.-]+)(?:/.*)?$"
)

def parse_github_url(url: str) -> tuple[str, str]:
    """Extract (owner, repo) from GitHub URL."""
    url = url.strip().rstrip("/")
    if url.endswith(".git"):
        url = url[:-4]
    match = GITHUB_URL_REGEX.match(url)
    if not match:
        raise HTTPException(
            status_code=400,
            detail="Invalid GitHub repository URL format. Example: https://github.com/owner/repo"
        )
    owner, repo = match.group(1), match.group(2)
    return owner, repo

async def download_github_repo(url: str, target_dir: str) -> str:
    """
    Download and extract a public GitHub repository zip.
    Returns extracted root path inside target_dir.
    """
    owner, repo = parse_github_url(url)
    
    # Branches to try downloading zip for
    branches = ["main", "master", "dev", "trunk"]
    zip_content = None
    successful_branch = None

    async with httpx.AsyncClient(follow_redirects=True, timeout=30.0) as client:
        # First check repo availability
        api_check_url = f"https://api.github.com/repos/{owner}/{repo}"
        try:
            resp = await client.get(api_check_url, headers={"User-Agent": "CodeMind-AI"})
            if resp.status_code == 404:
                raise HTTPException(
                    status_code=400,
                    detail=f"GitHub repository '{owner}/{repo}' not found or is private. Please ensure the repository is public."
                )
            elif resp.status_code == 403 and "rate limit" in resp.text.lower():
                # API rate limit hit, continue trying direct zip endpoints
                pass
            elif resp.status_code != 200:
                raise HTTPException(
                    status_code=resp.status_code,
                    detail=f"Could not access GitHub repository '{owner}/{repo}' (HTTP {resp.status_code})."
                )
        except httpx.RequestError as e:
            raise HTTPException(
                status_code=502,
                detail=f"Failed to connect to GitHub API: {str(e)}"
            )

        # Download zip archive
        for branch in branches:
            zip_url = f"https://github.com/{owner}/{repo}/archive/refs/heads/{branch}.zip"
            try:
                r = await client.get(zip_url, headers={"User-Agent": "CodeMind-AI"})
                if r.status_code == 200:
                    zip_content = r.content
                    successful_branch = branch
                    break
            except Exception:
                continue

        if not zip_content:
            # Fallback to codeload URL
            codeload_url = f"https://codeload.github.com/{owner}/{repo}/zip/refs/heads/main"
            try:
                r = await client.get(codeload_url, headers={"User-Agent": "CodeMind-AI"})
                if r.status_code == 200:
                    zip_content = r.content
            except Exception:
                pass

    if not zip_content:
        raise HTTPException(
            status_code=400,
            detail=f"Could not download repository archive from GitHub. The default branch might not be among ({', '.join(branches)}) or the repository is inaccessible."
        )

    # Save to temp zip file and safely extract
    temp_zip = os.path.join(target_dir, "repo.zip")
    try:
        with open(temp_zip, "wb") as f:
            f.write(zip_content)

        with zipfile.ZipFile(temp_zip, "r") as zip_ref:
            # Path traversal check
            target_path = Path(target_dir).resolve()
            for member in zip_ref.infolist():
                member_path = (target_path / member.filename).resolve()
                if not str(member_path).startswith(str(target_path)):
                    raise HTTPException(
                        status_code=400,
                        detail="Security error: Zip archive contains path traversal sequences."
                    )
            zip_ref.extractall(target_dir)

    finally:
        if os.path.exists(temp_zip):
            os.remove(temp_zip)

    # Locate extracted root folder
    extracted_items = os.listdir(target_dir)
    if len(extracted_items) == 1:
        single_item = os.path.join(target_dir, extracted_items[0])
        if os.path.isdir(single_item):
            # Move items up to target_dir if nested inside single top-level folder
            for item in os.listdir(single_item):
                shutil.move(os.path.join(single_item, item), target_dir)
            os.rmdir(single_item)

    return target_dir
