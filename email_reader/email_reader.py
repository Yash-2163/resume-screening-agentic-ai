# import win32com.client

# class EmailReader:
#     """Read Outlook emails using COM API (Windows only)."""

#     def __init__(self, folder_name="resumes_CFO_role"):
#         self.folder_name = folder_name

#         self.outlook = win32com.client.Dispatch("Outlook.Application")
#         self.namespace = self.outlook.GetNamespace("MAPI")
        
#         # Get all mail stores and search in each
#         self.folder = None
#         for store in self.namespace.Stores:
#             root = store.GetRootFolder()
#             self.folder = self._find_folder(root, folder_name)
#             if self.folder:
#                 break
        
#         if not self.folder:
#             print(f"Error: Folder '{folder_name}' not found.")
#             print("Available folders in all mail stores:")
#             for store in self.namespace.Stores:
#                 root = store.GetRootFolder()
#                 self._list_folders(root)
#             raise Exception(f"Folder '{folder_name}' not found in Outlook")

#     def _find_folder(self, parent_folder, target_name):
#         """Recursively search for a folder by name (case-insensitive)"""
#         try:
#             if parent_folder.Name.lower() == target_name.lower():
#                 return parent_folder
#             for folder in parent_folder.Folders:
#                 if folder.Name.lower() == target_name.lower():
#                     return folder
#                 found = self._find_folder(folder, target_name)
#                 if found:
#                     return found
#         except Exception:
#             pass
#         return None

#     def _list_folders(self, parent_folder, indent=0):
#         """Recursively list all subfolders to help debug folder names"""
#         try:
#             print(f"{'  ' * indent}- {parent_folder.Name}")
#             for folder in parent_folder.Folders:
#                 self._list_folders(folder, indent + 1)
#         except Exception as e:
#             pass

#     def fetch_emails(self):
#         """Fetch and return sorted email objects."""
#         items = self.folder.Items
#         items.Sort("[ReceivedTime]", True)  # newest first
        
#         # Convert COM collection to list for proper iteration
#         email_list = [item for item in items]
#         print(f"Debug: Found {len(email_list)} total items in folder")
        
#         return email_list
