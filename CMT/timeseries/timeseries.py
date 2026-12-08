# import module
import numpy as np
import bisect
import warnings
from scipy.stats import theilslopes, t
from datetime import datetime

# new object to store generic timeseries data
# MDH May 2026

class TimeSeriesSignal:
    def __init__(self, Name, Dates=None, Values=None, Errors=None, Sources=None):
        
        """

        Timeseries data object with methods for analysing the changing
        position of coastal change indicators

        MDH, May 2026

        """
        # name here, could be MHWS, VEdge etc.
        self.Name = Name

        # Keep all observation fields aligned, including optional metadata.
        self.Dates = list(Dates) if Dates is not None else []
        self.Values = list(Values) if Values is not None else []
        self.Errors = list(Errors) if Errors is not None else [None] * len(self.Dates)
        self.Sources = list(Sources) if Sources is not None else [None] * len(self.Dates)

        if not (len(self.Dates) == len(self.Values) == len(self.Errors) == len(self.Sources)):
            raise ValueError("Dates, Values, Errors and Sources must have the same length")

        # As with AddObservation, the last supplied observation wins for
        # identical datetimes. Keep distinct dates within a year.
        if self.Dates:
            observations = {
                date: (value, error, source)
                for date, value, error, source in zip(
                    self.Dates, self.Values, self.Errors, self.Sources
                )
            }
            self.Dates = sorted(observations)
            self.Values, self.Errors, self.Sources = map(
                list, zip(*(observations[date] for date in self.Dates))
            )

        self.OrdinalDates = None

        self.PreferredRate=None

        self.Results = {}

    def AddObservation(self, Date, Value, Error=None, Source=None):
        """Insert or replace an observation and invalidate the previous analysis."""
        Index = bisect.bisect_left(self.Dates, Date)

        if Index < len(self.Dates) and self.Dates[Index] == Date:
            self.Values[Index] = Value
            self.Errors[Index] = Error
            self.Sources[Index] = Source
        else:
            self.Dates.insert(Index, Date)
            self.Values.insert(Index, Value)
            self.Errors.insert(Index, Error)
            self.Sources.insert(Index, Source)

        # Recalculate only when Analyse (or an individual rate method) is called.
        self.OrdinalDates = None
        self.Results = {}
        self.PreferredRate = None

    def CalcEndPointRate(self):

        """
        End Point rate based on first and last observations in the timeseries

        MDH, May 2026

        """
    
        if not self.HasData(Minimum=2):
            return

        if self.OrdinalDates is None:
            self.Dates2Ordinal()

        # get total length of record in decimal years
        TotalDt = (self.OrdinalDates[-1] - self.OrdinalDates[0]) / 365.25

        if TotalDt == 0:
            return

        #Calculate rate
        Rate = (self.Values[-1] - self.Values[0]) / TotalDt

        # Calculate rate uncertainty
        Errors = self.ErrorsArray()
        if Errors is not None:
            RateUncertainty = np.sqrt(Errors[0]**2.+Errors[-1]**2.) / TotalDt
        else:
            RateUncertainty = None

        # save results
        self.Results["EPR"] = {
            "Method": "EPR",
            "Rate": Rate,
            "RateUncertainty": RateUncertainty,
            "StartDate": self.Dates[0],
            "EndDate": self.Dates[-1],
            "StartValue": self.Values[0],
            "EndValue": self.Values[-1],
        }
    
    def CalcOLSRate(self, Years=None, ResultName="OLS"):

        """
        Rate based on slope of ordinary least squares regression through timeseries

        If Years is provided, only observations within the last `Years`
        years of the timeseries are used.

        MDH, May 2026

        """

        if not self.HasData(Minimum=3):
            return

        if self.OrdinalDates is None:
            self.Dates2Ordinal()

        # convert lists to arrays
        DatesArray = self.OrdinalDates.astype(float)
        ValuesArray = self.ValuesArray()

        # optional recent-window filtering
        if Years is not None:

            EndDate = DatesArray[-1]
            StartDate = EndDate - Years * 365.25

            Mask = DatesArray >= StartDate

            DatesArray = DatesArray[Mask]
            ValuesArray = ValuesArray[Mask]

            if len(DatesArray) < 2:
                return
            
        # perform OLS
        Slope, Intercept = np.polyfit(DatesArray, ValuesArray, 1)

        # Calculate residuals and rate
        FittedValues = Slope*DatesArray + Intercept
        Residuals = ValuesArray - FittedValues
        Rate = Slope * 365.25

        # Set default uncertainty values.
        Residual_SE = None
        Rate_SE = None
        Rate_CI95 = None
        R2 = None

        # Calculate uncertainty
        NObs = len(ValuesArray)

        if NObs > 2:
            
            #Get variance in residuals
            Residual_SS = np.sum(Residuals**2) 
            Residual_Variance = Residual_SS / (NObs - 2)
            Residual_SE = np.sqrt(Residual_Variance)
            Sxx = np.sum((DatesArray-np.mean(DatesArray))**2)
            
            # get temporal spread
            Total_SS = np.sum((ValuesArray - np.mean(ValuesArray))**2)

            # calculate R2
            R2 = round(1. - (Residual_SS / Total_SS), 3)
            
            # get standard error on the Slope
            Rate_SE = np.sqrt(Residual_Variance / Sxx) * 365.25
            Rate_CI95 = 1.96 * Rate_SE

        # save results
        self.Results[ResultName] = {
            "Method": "Ordinary Least Squares" if Years is None else f"OLS last {Years} years",
            "Rate": Rate,
            "RateSE": Rate_SE,
            "ResidualSE": Residual_SE,
            "RateUncertainty": Rate_CI95,
            "Intercept": Intercept,
            "Fitted": FittedValues,
            "Residuals": Residuals,
            "R2": R2,
            "N": NObs,
            "Years": Years,
            "StartDate": DatesArray[0],
            "EndDate": DatesArray[-1],
        }
    
    def CalcTheilSenRate(self):

        """
        Rate based on median slopes

        MDH, May 2026

        """

        if not self.HasData(Minimum=3):
            return

        if self.OrdinalDates is None:
            self.Dates2Ordinal()

        # convert lists to arrays
        DatesArray = self.OrdinalDates.astype(float)
        ValuesArray = self.ValuesArray()

        # perform theil sen rate analysis
        Slope_Days, Intercept, Slope_Low, Slope_High = theilslopes(ValuesArray, DatesArray, alpha=0.95)

        # get rates in per year
        Rate = Slope_Days * 365.25
        Rate_Low = Slope_Low * 365.25
        Rate_High = Slope_High * 365.25

        # Calculate residuals and rate
        FittedValues = Slope_Days*DatesArray + Intercept
        Residuals = ValuesArray - FittedValues

        # Set default uncertainty values.
        Residual_SE = None
        Rate_SE = None
        R2 = None

        # Calculate uncertainty
        NObs = len(ValuesArray)

        if NObs > 2:
            
            #Get variance in residuals
            Residual_SS = np.sum(Residuals**2) 
            Residual_Variance = Residual_SS / (NObs - 2)
            Sxx = np.sum((DatesArray-np.mean(DatesArray))**2)
            Residual_SE = np.sqrt(Residual_Variance)

            # get temporal spread
            Total_SS = np.sum((ValuesArray - np.mean(ValuesArray))**2)

            # calculate R2
            R2 = round(1. - (Residual_SS / Total_SS), 3)

        self.Results["TheilSen"] = {
            "Method": "Theil-Sen Regression",
            "Rate": Rate,
            "RateCI95": (Rate_Low, Rate_High),
            "ResidualSE": Residual_SE,
            "Intercept": Intercept,
            "Fitted": FittedValues,
            "Residuals": Residuals,
            "R2": R2,
            "N": len(self.Values),
        }    
    
    def CalcTimeWeightedRegression(self, TauYears):

        """
        Fit a linear trend with exponential recency and inverse-variance
        weights. TauYears is the e-folding timescale in years.

        RateSE is the larger of HC3 and propagated measurement-error SE.
        ResidualSE describes aggregate, temporally weighted positional scatter.
        RateUncertainty is an approximate 95% half-width using Student's t.
        Independent observations are assumed; neither interval accounts for
        temporal autocorrelation or changes in underlying coastal behaviour.
        """

        self.Results.pop("TWR", None)
        if not np.isfinite(TauYears) or TauYears <= 0:
            raise ValueError("TauYears must be finite and positive")

        if not self.HasData(Minimum=3):
            return None

        if self.OrdinalDates is None:
            self.Dates2Ordinal()

        DatesArray = self.OrdinalDates.astype(float)
        ValuesArray = self.ValuesArray()
        NObs = len(ValuesArray)
        MaxDate = np.max(DatesArray)
        Years = (DatesArray - MaxDate) / 365.25
        RecencyWeights = np.exp(Years / TauYears)

        Errors = self.ErrorsArray()
        if Errors is not None and not np.all(np.isfinite(Errors) & (Errors > 0)):
            warnings.warn(
                f"{self.Name}: TWR requires all positional errors to be finite "
                "and positive, or all absent; TWR skipped.",
                RuntimeWarning, stacklevel=2
            )
            return None

        if not np.all(np.isfinite(ValuesArray)):
            warnings.warn(f"{self.Name}: nonfinite positions; TWR skipped.",
                          RuntimeWarning, stacklevel=2)
            return None

        # Normalised objective weights, not weights on unsquared residuals.
        # Log scaling avoids overflow when positional errors differ greatly.
        LogWeights = Years / TauYears
        if Errors is not None:
            LogWeights = LogWeights - 2.0 * np.log(Errors)
        Weights = np.exp(LogWeights - np.max(LogWeights))
        Weights /= np.sum(Weights)

        # Analytic WLS, centred in years for numerical stability.
        # This is equivalent to polyfit(..., w=sqrt(Weights)).
        MeanYear = np.sum(Weights * Years)
        MeanValue = np.sum(Weights * ValuesArray)
        X = Years - MeanYear
        Sxx = np.sum(Weights * X**2)
        if not np.isfinite(Sxx) or Sxx <= 0:
            warnings.warn(f"{self.Name}: no weighted temporal spread; TWR skipped.",
                          RuntimeWarning, stacklevel=2)
            return None

        # SlopeCoefficients maps observation positions directly to m/year.
        SlopeCoefficients = Weights * X / Sxx
        Rate = np.sum(SlopeCoefficients * (ValuesArray - MeanValue))
        Intercept = MeanValue - Rate * (MaxDate / 365.25 + MeanYear)
        FittedValues = MeanValue + Rate * X
        Residuals = ValuesArray - FittedValues

        # H_ij = Weights[j] + X[i] * SlopeCoefficients[j].
        # Only its diagonal and row norms are needed, so avoid an N x N matrix.
        Leverage = Weights + X * SlopeCoefficients

        # HC3 covariance of the slope for independent heteroskedastic errors.
        # A unit-leverage observation has no identifiable leave-one-out residual.
        Rate_SE = None
        Rate_CI95 = None
        if np.all(1.0 - Leverage > 1e-10):
            HC3_SE = np.linalg.norm(SlopeCoefficients * Residuals / (1.0 - Leverage))
            if Errors is not None:
                Measurement_SE = np.linalg.norm(SlopeCoefficients * Errors)
                # A pragmatic floor, not an independent additional variance term.
                Rate_SE = max(HC3_SE, Measurement_SE)
            else:
                Rate_SE = HC3_SE
            Rate_CI95 = t.ppf(0.975, NObs - 2) * Rate_SE
        else:
            warnings.warn(f"{self.Name}: TWR rate uncertainty cannot be estimated "
                          "because an observation has near-unit leverage.",
                          RuntimeWarning, stacklevel=2)

        # Fit-adjusted temporally weighted residual scatter in metres.
        # Under a working common residual variance, the expected weighted RSS
        # is variance * trace(Q (I-H)(I-H)^T), Q = diag(RecencyWeights).
        # This reduces to RSS/(N-2) for ordinary least squares.
        RowNormSquared = (np.sum(Weights**2)
                          + 2.0 * X * np.sum(Weights * SlopeCoefficients)
                          + X**2 * np.sum(SlopeCoefficients**2))
        ResidualDF = np.sum(RecencyWeights * (1.0 - 2.0 * Leverage + RowNormSquared))
        Residual_SE = None
        if ResidualDF > 1e-12 * np.sum(RecencyWeights):
            Residual_SE = np.sqrt(np.sum(RecencyWeights * Residuals**2) / ResidualDF)

        # Use the same objective weights in both sums of squares.
        Total_SS = np.sum(Weights * (ValuesArray - MeanValue)**2)
        R2 = None
        if np.ptp(ValuesArray) > 0 and Total_SS > 0:
            R2 = round(1.0 - np.sum(Weights * Residuals**2) / Total_SS, 3)

        self.Results["TWR"] = {
            "Method": "Time-weighted Regression",
            "Rate": Rate,
            "RateSE": Rate_SE,
            "ResidualSE": Residual_SE,
            "RateUncertainty": Rate_CI95,
            "Intercept": Intercept,
            "Fitted": FittedValues,
            "Residuals": Residuals,
            "R2": R2,
            "Weights": Weights,
            "TauYears": TauYears,
            "N": NObs,
        }

    def Analyse(self, TauYears=10):
        """
        Wrapper function to launch all forms of regression analysis
        
        MDH, May 2026
        
        """
        self.CalcEndPointRate()
        self.CalcOLSRate()
        self.CalcOLSRate(Years=5, ResultName="OLS5")
        self.CalcOLSRate(Years=10, ResultName="OLS10")
        self.CalcTheilSenRate()
        self.CalcTimeWeightedRegression(TauYears)

    """ FIGURE THESE OUT LATER"""
    def Dates2Ordinal(self):
        self.OrdinalDates = np.array([d.toordinal() for d in self.Dates])
        return self.OrdinalDates

    def HasData(self, Minimum=2):
        return len(self.Dates) >= Minimum and len(self.Values) >= Minimum
    
    def ValuesArray(self):
        return np.asarray(self.Values, dtype=float)

    def ErrorsArray(self):
        if len(self.Errors) == 0 or all(Error is None for Error in self.Errors):
            return None
        return np.asarray(self.Errors, dtype=float)

    def get_GeoJSONRecord(self):

        """ 
        build record in a style suitable for storage in json/geojson

        MDH, July 2026

        """

        # Build one dictionary for each observation
        Observations = []

        for Date, Distance, Error, Source in zip(self.Dates, self.Values, self.Errors, self.Sources, strict=True):

            # Build the observation dict
            Observation = {
                "Date": Date.isoformat(),
                "Distance": float(Distance),
                "Error": None if Error is None else self._ToJSONCompatible(float(Error)),
                "Source": None if Source is None else str(Source),
            }

            # add it to the list
            Observations.append(Observation)

        # Build the complete time-series record
        Record = {
            "Name": self.Name,
            "Observations": Observations,
            "Results": {},
        }

        # Add analytical results
        for Name, Result in self.Results.items():

            ThisResult = {}

            for Key, Value in Result.items():
                ThisResult[Key] = self._ToJSONCompatible(Value)

            Record["Results"][Name] = ThisResult

        return Record

    def _ToJSONCompatible(self, Value):

        """
        Convert Python and NumPy values into JSON-compatible values.

        MDH, July 2026
        """

        if isinstance(Value, np.ndarray):
            return [self._ToJSONCompatible(Item) for Item in Value.tolist()]

        if isinstance(Value, dict): 
            return { Key: self._ToJSONCompatible(Item) for Key, Item in Value.items() }

        if isinstance(Value, (list, tuple)):
            return [self._ToJSONCompatible(Item) for Item in Value]

        if isinstance(Value, np.floating):
            Value = float(Value)

        elif isinstance(Value, np.integer):
            return int(Value)

        if isinstance(Value, datetime):
            return Value.isoformat()

        if isinstance(Value, float) and not np.isfinite(Value):
            return None

        return Value