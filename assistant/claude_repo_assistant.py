import os
import sys
import glob
import shutil
import json
import re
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
        
        # File types to read/write
        self.editable_extensions = {
            '.py', '.js', '.ts', '.jsx', '.tsx', '.html', '.css', '.scss',
            '.json', '.yaml', '.yml', '.md', '.txt', '.xml', '.sql',
            '.sh', '.bat', '.dockerfile', '.gitignore', '.env.example',
            '.c', '.cpp', '.h', '.java', '.go', '.rs', '.php', '.rb'
        }
        
        # Initialize file operations log
        self.operations_log = []

    def find_files(self, filename_pattern, exact_match=False):
        """Find files matching a pattern in the repository"""
        try:
            matches = []
            
            # Search recursively in current directory
            for root, dirs, files in os.walk('.'):
                # Skip certain directories
                dirs[:] = [d for d in dirs if d not in {'.git', '__pycache__', 'node_modules', '.vscode', '.idea', 'venv', 'env', 'dist', 'build', '.next', '.claude_backups'}]
                
                for file in files:
                    if exact_match:
                        if file == filename_pattern:
                            matches.append(Path(root) / file)
                    else:
                        # Case-insensitive pattern matching
                        if filename_pattern.lower() in file.lower():
                            matches.append(Path(root) / file)
            
            return sorted(matches)
        except Exception as e:
            print(f"Error searching for files: {e}")
            return []

    def extract_filename_from_request(self, message):
        """Extract filename patterns from natural language requests"""
        # Common patterns for file references
        patterns = [
            r'(?:for|in|file|script|component)\s+([^\s,]+\.(?:py|js|ts|jsx|tsx|html|css|scss|json|yaml|yml|md|txt|xml|sql|sh|bat|dockerfile))',
            r'([^\s,]+\.(?:py|js|ts|jsx|tsx|html|css|scss|json|yaml|yml|md|txt|xml|sql|sh|bat|dockerfile))',
            r'(?:the|this|that)\s+([^\s,]+(?:\.(?:py|js|ts|jsx|tsx|html|css|scss|json|yaml|yml|md|txt|xml|sql|sh|bat|dockerfile))?)',
            r'([A-Z][a-zA-Z0-9_]*\.(?:py|js|ts|jsx|tsx|html|css|scss|json))',  # CamelCase files
        ]
        
        found_files = []
        for pattern in patterns:
            matches = re.findall(pattern, message, re.IGNORECASE)
            found_files.extend(matches)
        
        return found_files

    def analyze_request_intent(self, message):
        """Analyze what the user wants to do"""
        message_lower = message.lower()
        
        intents = {
            'analyze': ['analyze', 'analyse', 'review', 'check', 'examine', 'look at', 'inspect'],
            'improve': ['improve', 'optimize', 'enhance', 'refactor', 'better', 'fix'],
            'create': ['create', 'make', 'generate', 'write', 'build'],
            'modify': ['modify', 'change', 'update', 'edit', 'alter'],
            'debug': ['debug', 'fix', 'error', 'bug', 'issue', 'problem'],
            'explain': ['explain', 'describe', 'what does', 'how does', 'understand']
        }
        
        detected_intents = []
        for intent, keywords in intents.items():
            if any(keyword in message_lower for keyword in keywords):
                detected_intents.append(intent)
        
        return detected_intents

    def auto_process_request(self, message):
        """Automatically process natural language requests"""
        # Extract filenames from the message
        potential_files = self.extract_filename_from_request(message)
        
        # Find actual files
        found_files = []
        for filename in potential_files:
            # Try exact match first
            exact_matches = self.find_files(filename, exact_match=True)
            if exact_matches:
                found_files.extend(exact_matches)
            else:
                # Try pattern match
                pattern_matches = self.find_files(filename, exact_match=False)
                found_files.extend(pattern_matches)
        
        # Remove duplicates while preserving order
        found_files = list(dict.fromkeys(found_files))
        
        # Analyze intent
        intents = self.analyze_request_intent(message)
        
        if not found_files:
            return None, None, intents
        
        return found_files, potential_files, intents

    def create_intelligent_response(self, message, found_files, intents):
        """Create an intelligent response with file context"""
        
        # Inject files into context
        file_contents = []
        for file_path in found_files[:5]:  # Limit to first 5 files to avoid token limits
            content = self.read_file(str(file_path))
            if not content.startswith("Error") and not content.startswith("File"):
                file_contents.append(f"=== {file_path} ===\n{content}\n")
        
        if not file_contents:
            return "❌ Could not read the specified files."
        
        # Create context-aware prompt
        context_prompt = f"""
I have automatically found and analyzed the following files based on your request:

{chr(10).join(file_contents)}

Original request: "{message}"

Detected intents: {', '.join(intents) if intents else 'general analysis'}

Please provide a comprehensive response that:
1. Analyzes the code structure and quality
2. Identifies potential improvements or issues
3. If improvement is requested, provide the improved code using these commands:
   - /write <file_path> <content> - to overwrite with improved version
   - /create <file_path> <content> - to create new files
   - /append <file_path> <content> - to add to existing files

Use the file operation commands directly in your response when you want to make changes.
"""
        
        return context_prompt

    # ... (keeping all the existing methods: backup_file, write_file, etc.) ...
    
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
            
            if path.suffix.lower() not in self.editable_extensions:
                return f"❌ File type not supported for writing: {path.suffix}"
            
            backup_path = None
            if backup and path.exists():
                backup_path = self.backup_file(file_path)
            
            path.parent.mkdir(parents=True, exist_ok=True)
            
            with open(path, 'w', encoding='utf-8') as f:
                f.write(content)
            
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
            
            if path.suffix.lower() not in self.editable_extensions:
                return f"❌ File type not supported for writing: {path.suffix}"
            
            backup_path = None
            if path.exists():
                backup_path = self.backup_file(file_path)
            
            path.parent.mkdir(parents=True, exist_ok=True)
            
            with open(path, 'a', encoding='utf-8') as f:
                f.write(content)
            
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
            
            if path.suffix.lower() not in self.editable_extensions:
                return f"❌ File type not supported for creation: {path.suffix}"
            
            path.parent.mkdir(parents=True, exist_ok=True)
            
            with open(path, 'w', encoding='utf-8') as f:
                f.write(content)
            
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
            
            backup_path = self.backup_file(file_path)
            path.unlink()
            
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
        parts = command.split(' ', 2)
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
        
        # Navigation
        elif cmd == "/cd":
            if len(parts) < 2:
                return f"📍 Current directory: {os.getcwd()}\nUsage: /cd <path>"
            
            new_path = parts[1]
            try:
                if new_path == "..":
                    new_path = Path.cwd().parent
                elif new_path == "~":
                    new_path = Path.home()
                elif new_path.startswith("~/"):
                    new_path = Path.home() / new_path[2:]
                else:
                    new_path = Path(new_path).resolve()
                
                if new_path.exists() and new_path.is_dir():
                    os.chdir(new_path)
                    self.current_dir = str(new_path)
                    return f"📍 Changed to: {new_path}"
                else:
                    return f"❌ Directory not found: {new_path}"
                    
            except Exception as e:
                return f"❌ Error changing directory: {str(e)}"
        
        elif cmd == "/pwd":
            return f"📍 Current directory: {os.getcwd()}"
        
        # Find files command
        elif cmd == "/find":
            if len(parts) < 2:
                return "Usage: /find <filename_pattern>"
            pattern = parts[1]
            matches = self.find_files(pattern)
            if matches:
                return "🔍 Found files:\n" + "\n".join([f"📄 {f}" for f in matches])
            else:
                return f"❌ No files found matching: {pattern}"
        
        return None

    def chat(self, message):
        try:
            # Check if it's a file command
            if message.startswith('/'):
                command_result = self.process_command(message)
                if command_result:
                    return command_result
            
            # Auto-process natural language requests
            found_files, potential_files, intents = self.auto_process_request(message)
            
            if found_files:
                # Show what files were found
                files_info = f"🔍 **Auto-detected files:** {', '.join(str(f) for f in found_files[:3])}"
                if len(found_files) > 3:
                    files_info += f" (and {len(found_files) - 3} more)"
                print(f"\n{files_info}")
                print(f"🎯 **Detected intents:** {', '.join(intents) if intents else 'general analysis'}")
                print("🔄 **Processing...**")
                
                # Create intelligent context-aware prompt
                enhanced_message = self.create_intelligent_response(message, found_files, intents)
                self.conversation_history.append({"role": "user", "content": enhanced_message})
            else:
                # Regular conversation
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
            
            # Process any commands in Claude's response
            processed_response = self.process_claude_commands(assistant_message)
            
            return processed_response
            
        except Exception as e:
            return f"Error: {str(e)}"

    def process_claude_commands(self, response):
        """Process file operation commands in Claude's response"""
        lines = response.split('\n')
        processed_lines = []
        i = 0
        
        while i < len(lines):
            line = lines[i].strip()
            
            # Check if line contains a file operation command
            if line.startswith('/write') or line.startswith('/create') or line.startswith('/append'):
                try:
                    # Handle multi-line content for file operations
                    parts = line.split(' ', 2)
                    if len(parts) >= 2:
                        command = parts[0]
                        file_path = parts[1]
                        
                        # Collect content - it might span multiple lines
                        content_lines = []
                        
                        if len(parts) >= 3:
                            # Content started on same line
                            content_lines.append(parts[2])
                        
                        # Look for additional content in following lines
                        j = i + 1
                        while j < len(lines):
                            next_line = lines[j]
                            # Stop if we hit another command or empty line followed by text
                            if (next_line.strip().startswith('/') or 
                                (next_line.strip() == '' and j + 1 < len(lines) and 
                                not lines[j + 1].startswith('    ') and 
                                not lines[j + 1].startswith('\t'))):
                                break
                            content_lines.append(next_line)
                            j += 1
                        
                        # Join content and clean it up
                        content = '\n'.join(content_lines).strip()
                        
                        # Remove markdown code blocks if present
                        if content.startswith('```') and content.endswith('```'):
                            content_split = content.split('\n')
                            if len(content_split) > 2:
                                # Remove first and last lines (the ``` markers)
                                content = '\n'.join(content_split[1:-1])
                        
                        # Execute the command
                        if command == '/write':
                            result = self.write_file(file_path, content)
                        elif command == '/create':
                            result = self.create_file(file_path, content)
                        elif command == '/append':
                            result = self.append_to_file(file_path, content)
                        
                        processed_lines.append(f"🤖 **Executed:** {command} {file_path}")
                        processed_lines.append(f"📋 **Result:** {result}")
                        
                        # Skip the lines we've processed
                        i = j - 1
                    else:
                        processed_lines.append(line)
                except Exception as e:
                    processed_lines.append(f"❌ **Error executing command:** {line}")
                    processed_lines.append(f"🔍 **Error details:** {str(e)}")
            
            elif line.startswith('/delete') or line.startswith('/rm'):
                try:
                    parts = line.split(' ', 1)
                    if len(parts) >= 2:
                        file_path = parts[1]
                        result = self.delete_file(file_path)
                        processed_lines.append(f"🤖 **Executed:** {line}")
                        processed_lines.append(f"📋 **Result:** {result}")
                    else:
                        processed_lines.append(line)
                except Exception as e:
                    processed_lines.append(f"❌ **Error executing command:** {line}")
            else:
                processed_lines.append(line)
            
            i += 1
        
        return '\n'.join(processed_lines)

    def clear_history(self):
        """Clear conversation history"""
        self.conversation_history = []
        print("🧹 Conversation history cleared.")

    def run(self):
        """Main run loop"""
        print("🤖 Claude Repository Assistant - AI-Powered Edition")
        print("=" * 70)
        print("🧠 **INTELLIGENT FEATURES:**")
        print("  • Auto-detects files from natural language")
        print("  • Automatically analyzes and improves code")
        print("  • Executes file operations based on conversation")
        print()
        print("💬 **NATURAL LANGUAGE EXAMPLES:**")
        print("  'Analyze and improve App.tsx'")
        print("  'Review the main.py file for bugs'")
        print("  'Create a better version of utils.js'")
        print("  'Fix the issues in config.json'")
        print()
        print("📖 **MANUAL COMMANDS:**")
        print("  /find <pattern>         - Find files matching pattern")
        print("  /read <file>            - Read file content")
        print("  /write <file> <content> - Write content to file")
        print("  /tree                   - Show repository structure")
        print("  /clear                  - Clear conversation history")
        print("=" * 70)
        print(f"📍 Working in: {os.getcwd()}")
        print()
        
        while True:
            try:
                user_input = input("\n💬 You: ").strip()
                
                if not user_input:
                    continue
                    
                if user_input.lower() in ['/quit', '/exit']:
                    print("👋 Goodbye!")
                    break
                elif user_input.lower() == '/clear':
                    self.clear_history()
                    continue
                elif user_input.lower() == '/help':
                    print("\n🤖 **Natural Language Examples:**")
                    print("  'Analyze App.tsx and suggest improvements'")
                    print("  'Review and fix main.py'")
                    print("  'Create an optimized version of utils.js'")
                    print("  'Debug the errors in config.json'")
                    print("\n📖 **Manual Commands:**")
                    print("  /find, /read, /write, /tree, /clear, /quit")
                    continue
                
                response = self.chat(user_input)
                print(f"\n🤖 Claude: {response}")
                
            except KeyboardInterrupt:
                print("\n👋 Goodbye!")
                break
            except EOFError:
                print("\n👋 Goodbye!")
                break

# This allows the file to be imported or run directly
if __name__ == "__main__":
    claude = ClaudeRepoAssistant()
    claude.run()