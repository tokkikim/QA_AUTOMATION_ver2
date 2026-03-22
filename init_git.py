import subprocess
import os

def run():
    try:
        print("Starting git init...")
        result = subprocess.run(["git", "init"], capture_output=True, text=True, check=True)
        print("STDOUT:", result.stdout)
        print("STDERR:", result.stderr)
        
        print("Starting git branch...")
        result = subprocess.run(["git", "branch", "-M", "main"], capture_output=True, text=True)
        print("STDOUT:", result.stdout)
        
        print("Starting git add...")
        result = subprocess.run(["git", "add", "."], capture_output=True, text=True)
        print("STDOUT:", result.stdout)
        
        print("Starting git commit...")
        result = subprocess.run(["git", "commit", "-m", "Initial commit"], capture_output=True, text=True)
        print("STDOUT:", result.stdout)
        print("STDERR:", result.stderr)
        
    except Exception as e:
        print("Error:", str(e))

if __name__ == "__main__":
    run()
    run()
