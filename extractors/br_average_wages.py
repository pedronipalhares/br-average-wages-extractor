"""
Extractor for Brazilian Average Wages data from IBGE
"""
import pandas as pd
import requests as rq
import numpy as np
import datetime as dt
from datetime import datetime, timedelta
import os, re, io, ssl, sys
import logging
from pathlib import Path
from import_utils import save_dataset, ensure_datasets_dir
from requests.adapters import HTTPAdapter

# Offline compatibility. `offline_io` is a top-level package at the repo root;
# we add the parent dir to sys.path so this works when run from extractors/.
# Tolerant to import failure so the extractor still runs without Offline.
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from offline_io import track_run, record_series  # noqa: E402
OFFLINE_ENABLED = True

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

class TLSAdapter(HTTPAdapter):
    def init_poolmanager(self, *args, **kwargs):
        context = ssl.create_default_context()
        context.check_hostname=True
        context.verify_mode = ssl.CERT_REQUIRED
        kwargs['ssl_context'] = context
        return super(TLSAdapter, self).init_poolmanager(*args, **kwargs)

class BrazilAverageWagesExtractor:
    """Extractor for Brazilian Average Wages data from IBGE"""
    
    def __init__(self):
        """Initialize the extractor"""
        # IBGE SIDRA API for table 6390, variable 5929 (average monthly nominal income)
        self.url = 'https://apisidra.ibge.gov.br/values/t/6390/n1/all/v/5929/p/all'
        self.filename = 'BR_AVERAGE_WAGES.csv'
        self.session = rq.Session()
        self.session.mount('https://', TLSAdapter())

    def fetch_data(self):
        """Fetch data from the IBGE API"""
        try:
            logger.info("Fetching average wages data from IBGE")
            response = self.session.get(self.url, timeout=(30, 120))
            response.raise_for_status()  # Ensure we notice bad responses
            df = pd.read_json(io.StringIO(response.text))
            
            # Remove the header row (first row contains column descriptions)
            df = df[1:]
            
            # Filter and rename columns based on the API response structure
            # D3C: Quarter Code (YYYYMM format)
            # D3N: Quarter Description 
            # V: Value in BRL
            df = df.filter(['D3C', 'D3N', 'V'], axis=1)
            df.columns = ['Quarter_Code', 'Quarter_Description', 'Average_Wage_BRL']
            
            # Convert values to numeric, handling any non-numeric values
            df['Average_Wage_BRL'] = pd.to_numeric(df['Average_Wage_BRL'], errors='coerce')
            
            # Remove rows with missing values
            df = df.dropna()
            
            logger.info(f"Successfully fetched {len(df)} records")
            return df
        except Exception as e:
            logger.error(f"Error fetching data: {str(e)}")
            raise

    def process_data(self, df):
        """Process the fetched data to extract monthly information"""
        try:
            logger.info("Processing average wages data")
            
            # Parse the quarter code to extract year and month
            df['Year'] = df['Quarter_Code'].astype(str).str[:4].astype(int)
            df['Month'] = df['Quarter_Code'].astype(str).str[-2:].astype(int)
            
            # Create a proper date column (using the end month of the quarter)
            df['Date'] = pd.to_datetime(dict(year=df['Year'], month=df['Month'], day=1))
            
            # Sort by date for better organization
            df = df.sort_values('Date')
            
            # Select final columns in logical order
            df = df[['Date', 'Year', 'Month', 'Quarter_Code', 'Quarter_Description', 'Average_Wage_BRL']]
            
            logger.info(f"Successfully processed data from {df['Date'].min().strftime('%Y-%m')} to {df['Date'].max().strftime('%Y-%m')}")
            return df
            
        except Exception as e:
            logger.error(f"Error processing data: {str(e)}")
            raise

    def save_to_csv(self, df):
        """Save the processed data to CSV"""
        try:
            output_path = save_dataset(df, self.filename, index=False)
            logger.info(f"Data saved to {output_path}")
        except Exception as e:
            logger.error(f"Error saving data: {str(e)}")
            raise

    def extract(self):
        """Extract and process the data"""
        df = self.fetch_data()
        df = self.process_data(df)
        self.save_to_csv(df)
        return df

def run():
    """Run the extractor"""
    with track_run("br_average_wages") as stats:
        try:
            start_time = datetime.now()
            logger.info(f"Starting Brazilian Average Wages extraction at {start_time}")

            extractor = BrazilAverageWagesExtractor()
            df = extractor.extract()

            # Offline compatibility: one value per date (quarterly moving average,
            # stamped to first day of end-of-quarter month). Simple (date, value).
            df_db = (
                df.assign(date=pd.to_datetime(df["Date"]).dt.date)
                  .rename(columns={"Average_Wage_BRL": "value"})
                  .dropna(subset=["value"])
                  [["date", "value"]]
                  .drop_duplicates(subset=["date"], keep="last")
            )
            result = record_series(
                df_db, series_id="BR_AVERAGE_WAGES", run_id=stats["run_id"]
            )
            stats["rows_written"] += result.rows_written
            stats["rows_added"]   += result.rows_added
            stats["rows_revised"] += result.rows_revised

            # Get summary statistics for logging
            min_date = df['Date'].min()
            max_date = df['Date'].max()
            latest_wage = df.loc[df['Date'].idxmax(), 'Average_Wage_BRL']

            end_time = datetime.now()
            duration = (end_time - start_time).total_seconds()

            logger.info(f"Data range: {min_date.strftime('%Y-%m')} to {max_date.strftime('%Y-%m')}")
            logger.info(f"Latest average wage: R$ {latest_wage:,.2f}")
            logger.info(f"Total records: {len(df)}")
            logger.info(f"Total execution time: {duration:.2f} seconds")
            logger.info(
                f"Compatibility hook: processed {result.rows_written}, added {result.rows_added}, "
                f"revised {result.rows_revised}"
            )

            return df

        except Exception as e:
            logger.error(f"Error running Brazilian Average Wages extractor: {str(e)}")
            raise

if __name__ == "__main__":
    run()
