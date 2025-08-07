import os
import sys
import glob
import shutil
import json
from pathlib import Path
from datetime import datetime
from anthropic import Anthropic

class ClaudeRepoAssistant:
    def __init__(self):
        # Get API key from environment variable
        api_key = os.getenv('ANTHROPIC_API_KEY')
        if not api_key:
            print("Error: ANTHROPIC_API_KEY environment variable not set")
            sys.exit(1)
        
        self.client = Anthropic(api_key=api_key)
        self.model = "claude-3-5-sonnet-20241022"
        self.conversation_history = []
        self.current_dir = os.getcwd()
        
        # Create backups directory
        self.backup_dir = Path(".claude_backups")
        self.backup_dir.mkdir(exist_ok=True)
        
        # File types to read/write (you can extend this)
        self.editable_extensions = {
            '.py', '.js', '.ts', '.jsx', '.tsx', '.html', '.css', '.scss',
            '.json', '.yaml', '.yml', '.md', '.txt', '.xml', '.sql',
            '.sh', '.bat', '.dockerfile', '.gitignore', '.env.example',
            '.c', '.cpp', '.h', '.java', '.go', '.rs', '.php', '.rb'
        }
        
        # Initialize file operations log
        self.operations_log = []

    def backup_file(self, file_path):
        """Create a backup of the file before modification"""
        try:
            original_path = Path(file_path)
            if not original_path.exists():
                return None
            
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            backup_name = f"{original_path.name}_{timestamp}.backup"
            backup_path = self.backup_dir / backup_name
            
            shutil.copy2(original_path, backup_path)
            return backup_path
        except Exception as e:
            print(f"⚠️ Warning: Could not create backup for {file_path}: {e}")
            return None

    def write_file(self, file_path, content, backup=True):
        """Write content to a file with optional backup"""
        try:
            path = Path(file_path)
            
            # Check if file extension is editable
            if path.suffix.lower() not in self.editable_extensions:
                return f"❌ File type not supported for writing: {path.suffix}"
            
            # Create backup if file exists and backup is requested
            backup_path = None
            if backup and path.exists():
                backup_path = self.backup_file(file_path)
            
            # Ensure parent directory exists
            path.parent.mkdir(parents=True, exist_ok=True)
            
            # Write the content
            with open(path, 'w', encoding='utf-8') as f:
                f.write(content)
            
            # Log the operation
            operation = {
                'timestamp': datetime.now().isoformat(),
                'action': 'write',
                'file': str(file_path),
                'backup': str(backup_path) if backup_path else None
            }
            self.operations_log.append(operation)
            
            result = f"✅ Successfully wrote to {file_path}"
            if backup_path:
                result += f"\n📦 Backup created: {backup_path}"
            
            return result
            
        except Exception as e:
            return f"❌ Error writing file: {str(e)}"

    def append_to_file(self, file_path, content):
        """Append content to a file"""
        try:
            path = Path(file_path)
            
            # Check if file extension is editable
            if path.suffix.lower() not in self.editable_extensions:
                return f"❌ File type not supported for writing: {path.suffix}"
            
            # Create backup if file exists
            backup_path = None
            if path.exists():
                backup_path = self.backup_file(file_path)
            
            # Ensure parent directory exists
            path.parent.mkdir(parents=True, exist_ok=True)
            
            # Append the content
            with open(path, 'a', encoding='utf-8') as f:
                f.write(content)
            
            # Log the operation
            operation = {
                'timestamp': datetime.now().isoformat(),
                'action': 'append',
                'file': str(file_path),
                'backup': str(backup_path) if backup_path else None
            }
            self.operations_log.append(operation)
            
            result = f"✅ Successfully appended to {file_path}"
            if backup_path:
                result += f"\n📦 Backup created: {backup_path}"
            
            return result
            
        except Exception as e:
            return f"❌ Error appending to file: {str(e)}"

    def create_file(self, file_path, content=""):
        """Create a new file"""
        try:
            path = Path(file_path)
            
            if path.exists():
                return f"❌ File already exists: {file_path}"
            
            # Check if file extension is editable
            if path.suffix.lower() not in self.editable_extensions:
                return f"❌ File type not supported for creation: {path.suffix}"
            
            # Ensure parent directory exists
            path.parent.mkdir(parents=True, exist_ok=True)
            
            # Create the file
            with open(path, 'w', encoding='utf-8') as f:
                f.write(content)
            
            # Log the operation
            operation = {
                'timestamp': datetime.now().isoformat(),
                'action': 'create',
                'file': str(file_path),
                'backup': None
            }
            self.operations_log.append(operation)
            
            return f"✅ Successfully created {file_path}"
            
        except Exception as e:
            return f"❌ Error creating file: {str(e)}"

    def delete_file(self, file_path):
        """Delete a file (with backup)"""
        try:
            path = Path(file_path)
            
            if not path.exists():
                return f"❌ File does not exist: {file_path}"
            
            # Create backup before deletion
            backup_path = self.backup_file(file_path)
            
            # Delete the file
            path.unlink()
            
            # Log the operation
            operation = {
                'timestamp': datetime.now().isoformat(),
                'action': 'delete',
                'file': str(file_path),
                'backup': str(backup_path) if backup_path else None
            }
            self.operations_log.append(operation)
            
            result = f"✅ Successfully deleted {file_path}"
            if backup_path:
                result += f"\n📦 Backup created: {backup_path}"
            
            return result
            
        except Exception as e:
            return f"❌ Error deleting file: {str(e)}"

    def restore_backup(self, backup_file):
        """Restore a file from backup"""
        try:
            backup_path = Path(backup_file)
            
            if not backup_path.exists():
                return f"❌ Backup file does not exist: {backup_file}"
            
            # Extract original filename from backup name
            backup_name = backup_path.name
            if '_' in backup_name and backup_name.endswith('.backup'):
                # Remove timestamp and .backup extension
                parts = backup_name.split('_')
                original_name = '_'.join(parts[:-1])  # Remove timestamp part
                original_path = backup_path.parent.parent / original_name
            else:
                return f"❌ Invalid backup file format: {backup_file}"
            
            # Restore the file
            shutil.copy2(backup_path, original_path)
            
            return f"✅ Successfully restored {original_path} from {backup_file}"
            
        except Exception as e:
            return f"❌ Error restoring backup: {str(e)}"

    def list_backups(self):
        """List all available backups"""
        try:
            backups = list(self.backup_dir.glob("*.backup"))
            if not backups:
                return "📦 No backups found."
            
            backups.sort(key=lambda x: x.stat().st_mtime, reverse=True)
            
            result = ["📦 Available backups:"]
            for backup in backups:
                stat = backup.stat()
                timestamp = datetime.fromtimestamp(stat.st_mtime).strftime("%Y-%m-%d %H:%M:%S")
                result.append(f"  {backup.name} (modified: {timestamp})")
            
            return "\n".join(result)
            
        except Exception as e:
            return f"❌ Error listing backups: {str(e)}"

    def show_operations_log(self):
        """Show recent file operations"""
        if not self.operations_log:
            return "📋 No file operations recorded."
        
        result = ["📋 Recent file operations:"]
        for op in self.operations_log[-10:]:  # Show last 10 operations
            timestamp = datetime.fromisoformat(op['timestamp']).strftime("%H:%M:%S")
            result.append(f"  [{timestamp}] {op['action'].upper()}: {op['file']}")
        
        return "\n".join(result)

    # ... (keeping all the previous read methods: list_files, read_file, get_repo_structure, search_files) ...

    def list_files(self, path=".", pattern="*", recursive=False):
        """List files in the given directory"""
        try:
            path = Path(path)
            if recursive:
                files = list(path.rglob(pattern))
            else:
                files = list(path.glob(pattern))
            
            files = [f for f in files if f.is_file()]
            files.sort()
            
            return files
        except Exception as e:
            return f"Error listing files: {str(e)}"

    def read_file(self, file_path):
        """Read content of a file"""
        try:
            path = Path(file_path)
            if not path.exists():
                return f"File not found: {file_path}"
            
            if not path.is_file():
                return f"Path is not a file: {file_path}"
            
            if path.suffix.lower() not in self.editable_extensions:
                return f"File type not supported: {path.suffix}"
            
            with open(path, 'r', encoding='utf-8') as f:
                content = f.read()
            
            return content
        except UnicodeDecodeError:
            return f"Cannot read file (binary or unsupported encoding): {file_path}"
        except Exception as e:
            return f"Error reading file: {str(e)}"

    def get_repo_structure(self, max_depth=3, ignore_dirs=None):
        """Get repository structure as a tree"""
        if ignore_dirs is None:
            ignore_dirs = {'.git', '__pycache__', 'node_modules', '.vscode', 
                          '.idea', 'venv', 'env', 'dist', 'build', '.next', '.claude_backups'}
        
        def build_tree(path, prefix="", current_depth=0):
            if current_depth > max_depth:
                return []
            
            items = []
            try:
                entries = sorted(Path(path).iterdir(), key=lambda x: (x.is_file(), x.name.lower()))
                
                for i, entry in enumerate(entries):
                    if entry.name.startswith('.') and entry.name not in {'.gitignore', '.env.example'}:
                        continue
                    
                    if entry.is_dir() and entry.name in ignore_dirs:
                        continue
                    
                    is_last = i == len(entries) - 1
                    current_prefix = "└── " if is_last else "├── "
                    items.append(f"{prefix}{current_prefix}{entry.name}")
                    
                    if entry.is_dir():
                        next_prefix = prefix + ("    " if is_last else "│   ")
                        items.extend(build_tree(entry, next_prefix, current_depth + 1))
            
            except PermissionError:
                pass
            
            return items
        
        tree = [f"📁 {Path.cwd().name}/"]
        tree.extend(build_tree(".", current_depth=0))
        return "\n".join(tree)

    def search_files(self, query, file_types=None):
        """Search for files containing specific text"""
        if file_types is None:
            file_types = self.editable_extensions
        
        results = []
        files = self.list_files(".", "*", recursive=True)
        
        for file_path in files:
            if file_path.suffix.lower() in file_types:
                content = self.read_file(file_path)
                if isinstance(content, str) and query.lower() in content.lower():
                    lines = content.split('\n')
                    matches = []
                    for i, line in enumerate(lines, 1):
                        if query.lower() in line.lower():
                            matches.append(f"  Line {i}: {line.strip()}")
                    
                    if matches:
                        results.append(f"\n📄 {file_path}:")
                        results.extend(matches[:5])
                        if len(matches) > 5:
                            results.append(f"  ... and {len(matches) - 5} more matches")
        
        return "\n".join(results) if results else "No matches found."

    def process_command(self, command):
        """Process special commands for file operations"""
        parts = command.split(' ', 2)  # Split into max 3 parts for content
        cmd = parts[0].lower()
        
        # Read operations
        if cmd == "/ls" or cmd == "/list":
            path = parts[1] if len(parts) > 1 else "."
            files = self.list_files(path)
            if isinstance(files, str):
                return files
            return "\n".join([f"📄 {f}" for f in files])
        
        elif cmd == "/tree":
            return self.get_repo_structure()
        
        elif cmd == "/read" or cmd == "/cat":
            if len(parts) < 2:
                return "Usage: /read <file_path>"
            file_path = parts[1]
            content = self.read_file(file_path)
            return f"📄 Content of {file_path}:\n\n{content}"
        
        elif cmd == "/search":
            if len(parts) < 2:
                return "Usage: /search <query>"
            query = " ".join(parts[1:])
            return f"🔍 Search results for '{query}':\n{self.search_files(query)}"
        
        # Write operations
        elif cmd == "/write":
            if len(parts) < 3:
                return "Usage: /write <file_path> <content>"
            file_path = parts[1]
            content = parts[2]
            return self.write_file(file_path, content)
        
        elif cmd == "/create":
            if len(parts) < 2:
                return "Usage: /create <file_path> [content]"
            file_path = parts[1]
            content = parts[2] if len(parts) > 2 else ""
            return self.create_file(file_path, content)
        
        elif cmd == "/append":
            if len(parts) < 3:
                return "Usage: /append <file_path> <content>"
            file_path = parts[1]
            content = parts[2]
            return self.append_to_file(file_path, content)
        
        elif cmd == "/delete" or cmd == "/rm":
            if len(parts) < 2:
                return "Usage: /delete <file_path>"
            file_path = parts[1]
            return self.delete_file(file_path)
        
        # Advanced operations
        elif cmd == "/inject":
            if len(parts) < 2:
                return "Usage: /inject <file_path1> [file_path2] ..."
            
            file_paths = parts[1:]
            injected_content = []
            for file_path in file_paths:
                content = self.read_file(file_path)
                if not content.startswith("Error") and not content.startswith("File"):
                    injected_content.append(f"=== {file_path} ===\n{content}\n")
                else:
                    injected_content.append(f"❌ {file_path}: {content}")
            
            if injected_content:
                full_content = "\n".join(injected_content)
                context_message = f"Here are the file contents for analysis:\n\n{full_content}"
                self.conversation_history.append({"role": "user", "content": context_message})
                return f"✅ Injected {len(file_paths)} file(s) into context for analysis."
            else:
                return "❌ No files were successfully injected."
        
        # Backup operations
        elif cmd == "/backups":
            return self.list_backups()
        
        elif cmd == "/restore":
            if len(parts) < 2:
                return "Usage: /restore <backup_file>"
            backup_file = parts[1]
            return self.restore_backup(backup_file)
        
        elif cmd == "/log":
            return self.show_operations_log()
        
        return None

    def chat(self, message):
        try:
            # Check if it's a file command
            if message.startswith('/'):
                command_result = self.process_command(message)
                if command_result:
                    return command_result
            
            # For write operations requested through natural language
            # We'll add a special system prompt to help Claude understand file operations
            if any(word in message.lower() for word in ['write', 'create', 'modify', 'update', 'save', 'edit']):
                system_context = """
You can perform file operations using these commands:
- /write <file_path> <content> - Write content to file (overwrites)
- /create <file_path> [content] - Create new file
- /append <file_path> <content> - Append to existing file
- /delete <file_path> - Delete file (creates backup)

When I ask you to create or modify files, please use these commands in your response.
"""
                self.conversation_history.append({"role": "user", "content": f"{system_context}\n\n{message}"})
            else:
                self.conversation_history.append({"role": "user", "content": message})
            
            # Keep conversation manageable
            if len(self.conversation_history) > 20:
                self.conversation_history = self.conversation_history[-20:]
            
            response = self.client.messages.create(
                model=self.model,
                max_tokens=4096,
                messages=self.conversation_history
            )
            
            assistant_message = response.content[0].text
            self.conversation_history.append({"role": "assistant", "content": assistant_message})
            
            return assistant_message
            
        except Exception as e:
            return f"Error: {str(e)}"

    def clear_history(self):
        """Clear conversation history"""
        self.conversation_history = []
        print("🧹 Conversation history cleared.")

def main():
    claude = ClaudeRepoAssistant()
    
    print("🤖 Claude Repository Assistant - Enhanced Edition")
    print("=" * 60)
    print("📖 READ Operations:")
    print("  /ls [path]              - List files in directory")
    print("  /tree                   - Show repository structure")
    print("  /read <file>            - Read file content")
    print("  /search <query>         - Search for text in files")
    print("  /inject <file1> [file2] - Inject file(s) into conversation")
    print()
    print("✏️  WRITE Operations:")
    print("  /write <file> <content> - Write content to file (overwrites)")
    print("  /create <file> [content] - Create new file")
    print("  /append <file> <content> - Append content to file")
    print("  /delete <file>          - Delete file (creates backup)")
    print()
    print("🔧 UTILITY Operations:")
    print("  /backups                - List available backups")
    print("  /restore <backup>       - Restore file from backup")
    print("  /log                    - Show recent operations")
    print("  /clear                  - Clear conversation history")
    print("  /quit or /exit          - Exit program")
    print("=" * 60)
    print(f"📍 Current directory: {os.getcwd()}")
    print(f"📦 Backups directory: {claude.backup_dir}")
    print()
    
    while True:
        try:
            user_input = input("\n💬 You: ").strip()
            
            if not user_input:
                continue
                
            # Handle exit commands
            if user_input.lower() in ['/quit', '/exit']:
                print("👋 Goodbye!")
                break
            elif user_input.lower() == '/clear':
                claude.clear_history()
                continue
            elif user_input.lower() == '/help':
                print("\n🤖 Available Commands:")
                print("READ: /ls, /tree, /read, /search, /inject")
                print("WRITE: /write, /create, /append, /delete")
                print("UTILITY: /backups, /restore, /log, /clear, /quit")
                continue
            
            # Get response from Claude
            response = claude.chat(user_input)
            print(f"\n🤖 Claude: {response}")
            
        except KeyboardInterrupt:
            print("\n👋 Goodbye!")
            break
        except EOFError:
            print("\n👋 Goodbye!")
            break

if __name__ == "__main__":
    main()