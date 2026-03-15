"""
ADEGuard - VAERS Data Loader
Loads and processes VAERS CSV files into structured format
Supports loading multiple years of data
"""

import pandas as pd
from pathlib import Path
from typing import Optional, Dict, List
from loguru import logger
from datetime import datetime
import re


class VAERSDataLoader:
    """Load and process VAERS dataset files."""
    
    def __init__(self, data_dir: str = "app/data"):
        """
        Initialize VAERS data loader.
        
        Args:
            data_dir: Directory containing VAERS CSV files
        """
        self.data_dir = Path(data_dir)
        self.data: Optional[pd.DataFrame] = None
        self.symptoms: Optional[pd.DataFrame] = None
        self.vaccines: Optional[pd.DataFrame] = None
        self.merged_data: Optional[pd.DataFrame] = None
        
        logger.info(f"VAERSDataLoader initialized with data_dir: {data_dir}")
    
    def find_vaers_files(self) -> Dict[str, List[Path]]:
        """
        Find all VAERS CSV files in the data directory.
        
        Returns:
            Dictionary with file types and their paths
        """
        files = {
            'data': [],
            'symptoms': [],
            'vax': []
        }
        
        if not self.data_dir.exists():
            logger.warning(f"Data directory not found: {self.data_dir}")
            return files
        
        for f in self.data_dir.glob("*.csv"):
            fname = f.name.upper()
            if 'VAERSDATA' in fname:
                files['data'].append(f)
            elif 'VAERSSYMPTOMS' in fname:
                files['symptoms'].append(f)
            elif 'VAERSVAX' in fname:
                files['vax'].append(f)
        
        # Sort by year (extract year from filename)
        for key in files:
            files[key] = sorted(files[key], key=lambda x: self._extract_year(x.name))
        
        logger.info(f"Found VAERS files: {len(files['data'])} data, {len(files['symptoms'])} symptoms, {len(files['vax'])} vax")
        
        return files
    
    def _extract_year(self, filename: str) -> int:
        """Extract year from filename like '2020VAERSDATA.csv'."""
        match = re.search(r'(\d{4})', filename)
        return int(match.group(1)) if match else 0
    
    def load_csv(self, filepath: Path, encoding: str = 'latin-1', nrows: Optional[int] = None) -> Optional[pd.DataFrame]:
        """
        Load a CSV file with error handling.
        
        Args:
            filepath: Path to CSV file
            encoding: File encoding
            nrows: Optional limit on rows to read
            
        Returns:
            DataFrame or None if loading fails
        """
        if not filepath.exists():
            logger.warning(f"File not found: {filepath}")
            return None
        
        try:
            logger.info(f"Loading {filepath.name}...")
            df = pd.read_csv(filepath, encoding=encoding, low_memory=False, nrows=nrows)
            logger.info(f"Loaded {len(df)} rows from {filepath.name}")
            return df
        except Exception as e:
            logger.error(f"Failed to load {filepath.name}: {e}")
            return None
    
    def load_all_years(self, max_rows_per_year: Optional[int] = None, years: Optional[List[int]] = None) -> bool:
        """
        Load VAERS data from all available years.
        
        Args:
            max_rows_per_year: Optional limit on rows per year file
            years: Optional list of specific years to load (e.g., [2023, 2024, 2025])
            
        Returns:
            True if at least some data was loaded
        """
        files = self.find_vaers_files()
        
        if not files['data']:
            logger.error("No VAERS data files found")
            return False
        
        # Load and concatenate data files
        data_frames = []
        symptoms_frames = []
        vax_frames = []
        
        for data_file in files['data']:
            year = self._extract_year(data_file.name)
            
            # Skip years not in filter
            if years and year not in years:
                continue
            
            df = self.load_csv(data_file, nrows=max_rows_per_year)
            if df is not None:
                df['SOURCE_YEAR'] = year
                data_frames.append(df)
        
        for symptoms_file in files['symptoms']:
            year = self._extract_year(symptoms_file.name)
            if years and year not in years:
                continue
            df = self.load_csv(symptoms_file, nrows=max_rows_per_year)
            if df is not None:
                symptoms_frames.append(df)
        
        for vax_file in files['vax']:
            year = self._extract_year(vax_file.name)
            if years and year not in years:
                continue
            df = self.load_csv(vax_file, nrows=max_rows_per_year)
            if df is not None:
                vax_frames.append(df)
        
        # Concatenate all years
        if data_frames:
            self.data = pd.concat(data_frames, ignore_index=True)
            logger.info(f"Total data records: {len(self.data)}")
        
        if symptoms_frames:
            self.symptoms = pd.concat(symptoms_frames, ignore_index=True)
            logger.info(f"Total symptoms records: {len(self.symptoms)}")
        
        if vax_frames:
            self.vaccines = pd.concat(vax_frames, ignore_index=True)
            logger.info(f"Total vaccine records: {len(self.vaccines)}")
        
        return self.data is not None and len(self.data) > 0
    
    def load_all_files(
        self, 
        data_file: str = "VAERSDATA.csv",
        symptoms_file: str = "VAERSSYMPTOMS.csv",
        vax_file: str = "VAERSVAX.csv"
    ) -> bool:
        """
        Load VAERS data files - tries multi-year first, then single file.
        
        Returns:
            True if at least the main data file loaded successfully
        """
        # First, try to load multi-year data
        files = self.find_vaers_files()
        
        if files['data']:
            # Load most recent 3 years for performance (can adjust)
            recent_years = sorted([self._extract_year(f.name) for f in files['data']])[-3:]
            logger.info(f"Loading data for years: {recent_years}")
            return self.load_all_years(years=recent_years)
        
        # Fallback to single file loading
        data_path = self.data_dir / data_file
        self.data = self.load_csv(data_path)
        
        symptoms_path = self.data_dir / symptoms_file
        self.symptoms = self.load_csv(symptoms_path)
        
        vax_path = self.data_dir / vax_file
        self.vaccines = self.load_csv(vax_path)
        
        if self.data is None:
            logger.error("Failed to load main VAERS data file")
            return False
        
        logger.info("VAERS data files loaded successfully")
        return True
    
    def merge_data(self) -> pd.DataFrame:
        """
        Merge all VAERS data files on VAERS_ID.
        
        Returns:
            Merged DataFrame
        """
        if self.data is None:
            raise ValueError("Data not loaded. Call load_all_files() first.")
        
        merged = self.data.copy()
        
        # Merge vaccines if available
        if self.vaccines is not None:
            # Get primary vaccine per report (first one)
            vax_primary = self.vaccines.groupby('VAERS_ID').first().reset_index()
            merged = merged.merge(vax_primary, on='VAERS_ID', how='left')
            logger.info("Merged vaccine data")
        
        # Merge symptoms if available (aggregate into list)
        if self.symptoms is not None:
            # Combine all symptoms per report
            symptom_cols = ['SYMPTOM1', 'SYMPTOM2', 'SYMPTOM3', 'SYMPTOM4', 'SYMPTOM5']
            available_cols = [c for c in symptom_cols if c in self.symptoms.columns]
            
            if available_cols:
                symptoms_agg = self.symptoms.groupby('VAERS_ID').agg({
                    col: lambda x: ', '.join(x.dropna().astype(str)) for col in available_cols
                }).reset_index()
                
                # Combine all symptom columns
                symptoms_agg['ALL_SYMPTOMS'] = symptoms_agg.apply(
                    lambda row: ', '.join(filter(None, [str(row.get(c, '')) for c in available_cols])), 
                    axis=1
                )
                
                merged = merged.merge(
                    symptoms_agg[['VAERS_ID', 'ALL_SYMPTOMS']], 
                    on='VAERS_ID', 
                    how='left'
                )
                logger.info("Merged symptoms data")
        
        self.merged_data = merged
        logger.info(f"Final merged dataset: {len(merged)} rows")
        
        return merged
    
    def clean_data(self, df: Optional[pd.DataFrame] = None) -> pd.DataFrame:
        """
        Clean and preprocess VAERS data.
        
        Args:
            df: DataFrame to clean (uses merged_data if None)
            
        Returns:
            Cleaned DataFrame
        """
        if df is None:
            df = self.merged_data
        
        if df is None:
            raise ValueError("No data to clean")
        
        df = df.copy()
        
        # Convert date columns
        date_columns = ['RECVDATE', 'VAX_DATE', 'ONSET_DATE', 'TODAYS_DATE']
        for col in date_columns:
            if col in df.columns:
                df[col] = pd.to_datetime(df[col], errors='coerce')
        
        # Clean age
        if 'AGE_YRS' in df.columns:
            df['AGE_YRS'] = pd.to_numeric(df['AGE_YRS'], errors='coerce')
            # Cap unreasonable ages
            df.loc[df['AGE_YRS'] > 120, 'AGE_YRS'] = None
            df.loc[df['AGE_YRS'] < 0, 'AGE_YRS'] = None
        
        # Create age groups
        df['AGE_GROUP'] = df['AGE_YRS'].apply(self._get_age_group)
        
        # Clean text fields
        text_columns = ['SYMPTOM_TEXT', 'ALL_SYMPTOMS', 'HISTORY', 'LAB_DATA']
        for col in text_columns:
            if col in df.columns:
                df[col] = df[col].fillna('').astype(str).str.strip()
        
        # Create severity indicator
        df['SEVERITY'] = df.apply(self._calculate_severity, axis=1)
        
        # Clean vaccine type
        if 'VAX_TYPE' in df.columns:
            df['VAX_TYPE'] = df['VAX_TYPE'].fillna('UNKNOWN').str.upper()
        
        if 'VAX_MANU' in df.columns:
            df['VAX_MANU'] = df['VAX_MANU'].fillna('UNKNOWN')
        
        logger.info(f"Data cleaned: {len(df)} rows")
        
        return df
    
    def _get_age_group(self, age: Optional[float]) -> str:
        """Categorize age into groups."""
        if pd.isna(age):
            return 'unknown'
        if age <= 2:
            return 'infant'
        elif age <= 12:
            return 'child'
        elif age <= 17:
            return 'adolescent'
        elif age <= 64:
            return 'adult'
        else:
            return 'elderly'
    
    def _calculate_severity(self, row: pd.Series) -> str:
        """Calculate severity based on outcome columns."""
        # Check severe indicators
        if row.get('DIED', '') == 'Y':
            return 'severe'
        if row.get('L_THREAT', '') == 'Y':
            return 'severe'
        if row.get('DISABLE', '') == 'Y':
            return 'severe'
        if row.get('HOSPITAL', '') == 'Y':
            return 'moderate'
        if row.get('ER_VISIT', '') == 'Y':
            return 'moderate'
        if row.get('RECOVD', '') == 'Y':
            return 'mild'
        
        return 'unknown'
    
    def get_statistics(self, df: Optional[pd.DataFrame] = None) -> Dict:
        """
        Calculate statistics from VAERS data.
        
        Args:
            df: DataFrame to analyze (uses merged_data if None)
            
        Returns:
            Dictionary with statistics
        """
        if df is None:
            df = self.merged_data
        
        if df is None:
            raise ValueError("No data available")
        
        # Severity distribution
        severity_dist = df['SEVERITY'].value_counts().to_dict()
        severity_stats = {
            'mild': severity_dist.get('mild', 0),
            'moderate': severity_dist.get('moderate', 0),
            'severe': severity_dist.get('severe', 0),
            'unknown': severity_dist.get('unknown', 0),
        }
        
        # Age distribution
        age_dist = df['AGE_GROUP'].value_counts().to_dict()
        age_stats = {
            'infant': age_dist.get('infant', 0),
            'child': age_dist.get('child', 0),
            'adolescent': age_dist.get('adolescent', 0),
            'adult': age_dist.get('adult', 0),
            'elderly': age_dist.get('elderly', 0),
            'unknown': age_dist.get('unknown', 0),
        }
        
        # Top vaccines
        top_vaccines = []
        if 'VAX_TYPE' in df.columns:
            vax_counts = df['VAX_TYPE'].value_counts().head(10)
            total = len(df)
            for vax, count in vax_counts.items():
                top_vaccines.append({
                    'name': str(vax),
                    'count': int(count),
                    'percentage': round((count / total) * 100, 1)
                })
        
        # Top symptoms (from ALL_SYMPTOMS or SYMPTOM_TEXT)
        top_ades = self._extract_top_symptoms(df)
        
        # Year distribution (if available)
        year_dist = {}
        if 'SOURCE_YEAR' in df.columns:
            year_dist = df['SOURCE_YEAR'].value_counts().sort_index().to_dict()
        
        return {
            'total_records': len(df),
            'severity_distribution': severity_stats,
            'age_distribution': age_stats,
            'top_drugs': top_vaccines,
            'top_ades': top_ades,
            'year_distribution': year_dist,
            'last_updated': datetime.now().isoformat()
        }
    
    def _extract_top_symptoms(self, df: pd.DataFrame, top_n: int = 10) -> List[Dict]:
        """Extract top symptoms from data."""
        # Common symptoms to look for
        symptom_keywords = [
            'headache', 'fatigue', 'fever', 'pain', 'nausea', 'dizziness',
            'chills', 'injection site', 'myalgia', 'arthralgia', 'vomiting',
            'rash', 'swelling', 'erythema', 'pruritus', 'dyspnea',
            'pyrexia', 'asthenia', 'malaise', 'lymphadenopathy'
        ]
        
        symptom_counts = {kw: 0 for kw in symptom_keywords}
        
        # Search in symptom text
        text_col = 'SYMPTOM_TEXT' if 'SYMPTOM_TEXT' in df.columns else 'ALL_SYMPTOMS'
        
        if text_col in df.columns:
            text_data = df[text_col].fillna('').str.lower()
            
            for keyword in symptom_keywords:
                count = text_data.str.contains(keyword, regex=False).sum()
                symptom_counts[keyword] = int(count)
        
        # Sort and format
        sorted_symptoms = sorted(symptom_counts.items(), key=lambda x: x[1], reverse=True)
        total = len(df)
        
        top_ades = []
        for symptom, count in sorted_symptoms[:top_n]:
            if count > 0:
                top_ades.append({
                    'name': symptom,
                    'count': count,
                    'percentage': round((count / total) * 100, 1)
                })
        
        return top_ades
    
    def get_sample_records(self, n: int = 100) -> List[Dict]:
        """Get sample records for display."""
        if self.merged_data is None:
            return []
        
        sample = self.merged_data.head(n)
        
        records = []
        for _, row in sample.iterrows():
            records.append({
                'vaers_id': str(row.get('VAERS_ID', '')),
                'age': row.get('AGE_YRS'),
                'sex': row.get('SEX', ''),
                'symptom_text': str(row.get('SYMPTOM_TEXT', ''))[:500],
                'vaccine': row.get('VAX_TYPE', ''),
                'manufacturer': row.get('VAX_MANU', ''),
                'severity': row.get('SEVERITY', 'unknown'),
                'died': row.get('DIED', '') == 'Y',
                'hospitalized': row.get('HOSPITAL', '') == 'Y',
                'year': row.get('SOURCE_YEAR', 'Unknown')
            })
        
        return records


# Global instance
vaers_loader = VAERSDataLoader()