#!/usr/bin/env python3
import os
import sys
import argparse
from pathlib import Path

def main():
    parser = argparse.ArgumentParser(
        description='Claude Repository Assistant - Launch in any directory',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python claude_launcher.py                    # Launch in current directory
  python claude_launcher.py /path/to/project   # Launch in specific directory  
  python claude_launcher.py ~/Documents/repo   # Launch using home path
  python claude_launcher.py --list-recent      # Show recently accessed repos
        """
    )
    
    parser.add_argument('path', nargs='?', default='.', 
                       help='Path to repository (default: current directory)')
    parser.add_argument('--list-recent', '-l', action='store_true',
                       help='List recently accessed repositories')
    
    args = parser.parse_args()
    
    # Handle recent repos tracking
    recent_repos_file = Path.home() / '.claude_recent_repos.txt'
    
    if args.list_recent:
        if recent_repos_file.exists():
            print("📚 Recently accessed repositories:")
            try:
                with open(recent_repos_file, 'r') as f:
                    lines = f.readlines()
                for i, line in enumerate(lines[-10:], 1):  # Show last 10
                    repo_path = line.strip()
                    repo_name = Path(repo_path).name
                    print(f"  {i}. {repo_name} ({repo_path})")
            except Exception as e:
                print(f"❌ Error reading recent repos: {e}")
        else:
            print("📚 No recent repositories found.")
        return
    
    # Resolve target directory
    try:
        if args.path == '.':
            target_path = Path.cwd()
        else:
            # Handle different path formats
            if args.path.startswith('~/'):
                target_path = Path.home() / args.path[2:]
            else:
                target_path = Path(args.path)
            
            target_path = target_path.resolve()
        
    except Exception as e:
        print(f"❌ Error resolving path '{args.path}': {e}")
        sys.exit(1)
    
    # Validate target directory
    if not target_path.exists():
        print(f"❌ Error: Path does not exist: {target_path}")
        print(f"💡 Tip: Make sure the path is correct and accessible")
        sys.exit(1)
    
    if not target_path.is_dir():
        print(f"❌ Error: Path is not a directory: {target_path}")
        sys.exit(1)
    
    # Change to target directory
    original_dir = Path.cwd()
    try:
        os.chdir(target_path)
        print(f"🚀 Starting Claude Repository Assistant")
        print(f"📍 Working in: {target_path}")
        
        # Track recent repos (fail silently if there are issues)
        try:
            recent_repos = []
            if recent_repos_file.exists():
                with open(recent_repos_file, 'r') as f:
                    recent_repos = [line.strip() for line in f.readlines() if line.strip()]
            
            # Add current repo to top of list (remove if already exists)
            current_repo = str(target_path)
            if current_repo in recent_repos:
                recent_repos.remove(current_repo)
            recent_repos.insert(0, current_repo)
            
            # Keep only last 20 repos
            recent_repos = recent_repos[:20]
            
            # Save back to file
            recent_repos_file.parent.mkdir(exist_ok=True)
            with open(recent_repos_file, 'w') as f:
                f.write('\n'.join(recent_repos))
        except Exception:
            pass  # Fail silently for recent repos tracking
        
        print()
        
        # Import and start the assistant
        try:
            from claude_repo_assistant import ClaudeRepoAssistant
            claude = ClaudeRepoAssistant()
            claude.run()
        except ImportError:
            print("❌ Error: Could not import claude_repo_assistant.py")
            print("💡 Make sure claude_repo_assistant.py is in the same directory as this launcher")
            sys.exit(1)
        except Exception as e:
            print(f"❌ Error starting Claude assistant: {e}")
            sys.exit(1)
            
    except Exception as e:
        print(f"❌ Error changing to directory: {e}")
        sys.exit(1)
    finally:
        # Return to original directory
        try:
            os.chdir(original_dir)
        except Exception:
            pass

if __name__ == "__main__":
    main()