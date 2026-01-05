"""
Django management command to load rules from Excel spreadsheet.
This command processes the Excel file and extracts business rules.
"""
import pandas as pd
from django.core.management.base import BaseCommand
from django.db import transaction
from app.models import ReversibilityParameter
import os
from pathlib import Path


class Command(BaseCommand):
    help = 'Load reversibility rules and parameters from Excel spreadsheet'

    def add_arguments(self, parser):
        parser.add_argument(
            '--file',
            type=str,
            default='REVERSIBILITY EXEMPLO.xlsx',
            help='Path to Excel file'
        )
        parser.add_argument(
            '--clear',
            action='store_true',
            help='Clear existing parameters before loading'
        )

    def handle(self, *args, **options):
        file_path = options['file']
        
        # Check if file exists
        if not os.path.exists(file_path):
            self.stdout.write(self.style.ERROR(f'File not found: {file_path}'))
            return

        # Clear existing parameters if requested
        if options['clear']:
            ReversibilityParameter.objects.all().delete()
            self.stdout.write(self.style.SUCCESS('Cleared existing parameters'))

        try:
            # Read all sheets from Excel
            excel_data = pd.read_excel(file_path, sheet_name=None)
            
            self.stdout.write(f'Found {len(excel_data)} sheet(s) in Excel file')
            
            # Process each sheet
            for sheet_name, df in excel_data.items():
                self.stdout.write(f'\nProcessing sheet: {sheet_name}')
                self.stdout.write(f'Shape: {df.shape}')
                self.stdout.write(f'Columns: {list(df.columns)}')
                
                # Display first few rows for analysis
                self.stdout.write('\nFirst 5 rows:')
                self.stdout.write(str(df.head()))
                
                # Try to identify parameter structure
                # This is a generic approach - will need to be customized based on actual Excel structure
                self._process_sheet(sheet_name, df)
            
            self.stdout.write(self.style.SUCCESS('\nExcel file processed successfully!'))
            self.stdout.write('\nPlease review the output above to understand the structure.')
            self.stdout.write('Then implement the specific rules in app/rules/reversibility_rules.py')
            
        except Exception as e:
            self.stdout.write(self.style.ERROR(f'Error processing Excel: {str(e)}'))
            import traceback
            self.stdout.write(traceback.format_exc())

    def _process_sheet(self, sheet_name, df):
        """
        Process a sheet and try to extract parameters.
        This method should be customized based on the actual Excel structure.
        """
        # Generic processing - will need customization
        # Look for common patterns: parameter names, values, formulas, etc.
        
        # Example: if sheet has columns like 'Parameter', 'Value', 'Formula'
        if 'Parameter' in df.columns and 'Value' in df.columns:
            with transaction.atomic():
                for _, row in df.iterrows():
                    param_name = f"{sheet_name}_{row['Parameter']}"
                    param_value = row['Value']
                    
                    ReversibilityParameter.objects.update_or_create(
                        name=param_name,
                        defaults={
                            'value': param_value,
                            'category': sheet_name,
                            'description': row.get('Description', ''),
                        }
                    )
        
        # Add more processing logic based on actual Excel structure
