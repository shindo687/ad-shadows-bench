========================================================================
DATASET TITLE
========================================================================
Ultrafast Pulsed Laser Annealing of Pd100-xSix Thin Films: raw and processed XRD data from PETRA III P07 experiment

========================================================================
GENERAL INFORMATION
========================================================================
* Dataset DOI: 10.5281/zenodo.20798555
* Contact Information: Dr. Oleksii Liubchenko     liubchenko@ifpan.edu.pl
* Date of Data Collection: 2023-08-10 to 2023-08-14

========================================================================
FUNDING & ACKNOWLEDGMENTS
========================================================================
National Science Centre (NCN) Funding:
This research was funded in whole or in part by the National Science 
Centre (NCN), Poland, under the OPUS 22 funding scheme.
* Grant Number: 2021/43/B/ST5/02480
* Project Title: "Ultrafast melting and crystallization of metals"

Facility Acknowledgment (PETRA III):
We acknowledge the Deutsches Elektronen-Synchrotron (DESY), a member of 
the Helmholtz Association (HGF), for the provision of experimental 
facilities. The synchrotron radiation X-ray diffraction experiments 
were performed at the High-Energy Material Science beamline P07 of the 
PETRA III storage ring. 
* Experiment/Proposal Number: I-20230294EC

========================================================================
DESY / PETRA III BEAMTIME METADATA
========================================================================
* Facility ---------------- PETRA III, DESY (Hamburg, Germany)
* Beamline / Setup -------- P07 / High-Energy Material Science (EH2)
* Proposal ID ------------- 20230294 (Type: I)
* Beamtime ID ------------- 11017285
* Proposal Title ---------- Total scattering measurements of thin metallic films
* Core Data Path ---------- /asap3/petra3/gpfs/p07/2023/data/11017285
* Beamtime Start ---------- 2023-08-10 09:00:00 (UTC)
* Beamtime End ------------ 2023-08-14 09:00:00 (UTC)
* Principal Investigator -- Ryszard Sobierajski (Polish Academy of Sciences)
* Project Leader ---------- Jerzy Antonowicz (Warsaw University of Technology)
* Beamline Contact -------- A.-C. Dippel

========================================================================
BEAMLINE TECHNICAL SPECIFICATIONS (P07 Setup)
========================================================================
* Primary X-ray Source ---- Synchrotron Radiation (PETRA III storage ring)
* Instrument Station ------ Experimental Hutch 2 (EH2)
* Detector Type ---------- Dectris Pilatus CdTe 2M 2D area detector
* Sample-to-Detector ----- 0.28286 m (~282.86 mm)
* X-ray Wavelength -------- 0.168746 Å (1.68746e-11 m)
* Photon Energy ----------- ~73.48 keV
* Calibration Standard ---- Cerium Dioxide (CeO2)
* Geometry Model ---------- PyFAI calibration model (poni_version: 2)

========================================================================
SAMPLE KEY & FILE NAMING CONVENTIONS
========================================================================

1. SAMPLE COMPOSITION KEY
Use this key to match the internal sample IDs (DKF###) used in the folder 
and file names to their official thin film chemical compositions:
* dkf409 ------ Pure Palladium film (Pd)
* dkf410 ------ Palladium-Silicon film (Pd97Si03)
* dkf411 ------ Palladium-Silicon film (Pd95Si05)
* dkf415 ------ Palladium-Silicon film (Pd90Si10)
* dkf412 ------ Palladium-Silicon film (Pd83Si17)
* dkf401/413 -- Support/Background/Dark frame references

2. FILE NAME COMPONENT DECODING
Most 1D patterns and 2D masks follow a standardized beamline string structure. 
Example file: "1_f_03_p1_dkf_410_m_1_00006_scan_12.dat"

* Prefix [1_ or 3_] ------- 1_ represents the data scan; 3_ indicates that 
                            for the corresponding pattern, the substrate 
                            background (SiN55_bkg.dat) was subtracted.
* Sample Holder [f_##] ---- The P07 sample holder number 
                            (e.g., f_03, f_10, f_12).
* Spot Number [p#] -------- The measured sample spot number (e.g., p1, p2).
* Sample ID [dkf_###] ----- Maps directly back to the composition key above.
* Run Number [#####] ------ The run sequence identifier number 
                            (e.g., 00006).
* Scan Index [scan_##] ---- The integrated pattern index step within that 
                            specific spatial area scan.
* Suffix [_bkg] ----------- Appended to the filename to further identify 
                            background-subtracted integrated 1D patterns.

========================================================================
DATA SUBSET & PUBLICATION SELECTION NOTE
========================================================================
The data files in this repository represent spatial scans measured over 
the surface area of the thin film samples. The file "scan_##" indices 
and raw file sequences correspond to sequential coordinate positions 
mapping physically over an area that passes directly through the laser-
irradiated spot.

Please note that while both the raw detector images (/raw_data/) and 
the integrated 1D patterns (/integrated_1D_patterns/) contain the complete, 
full sequence of spatial matrix steps recorded during the beamline run 
(covering the area far from the laser spot center, passing through the 
boundary, and moving completely through the irradiated spot zone), 
only specific scan positions were selected for the final figures and 
quantitative analysis in the journal publication. The entire spatial 
area dataset is provided here in its entirety to ensure complete 
experimental transparency.

Mapping of scans used in journal figures:
* DKF409 (Pd100) ------- Scans: 0 - 7
* DKF410 (Pd97Si03) ---- Scans: 7 - 12
* DKF411 (Pd95Si05) ---- Scans: 6 - 12
* DKF415 (Pd90Si10) ---- Scans: 0 - 5

========================================================================
FILE STRUCTURE & INVENTORY
========================================================================
The dataset is organized into four main functional directories to allow 
complete reconstruction from raw images to final analyzed data states.

├───calibration/
│       Contains instrument geometry calibration files for PyFAI.
│       - CeO2_averaged_2D_image.h5: Summed calibrant detector frame.
│       - CeO2_PyFAI_calibration.poni: PyFAI geometry parameters file.
│       - mask_exp.edf: Active global integration pixel mask.
│   
├───data_analysis/
│   │   Contains sample data evaluation workflows, structure files (.str), 
│   │   and Rietveld refinement outputs.
│   │   - Palladium_COD_9012962.str: Pure Palladium Profex structure file.
│   │
│   ├───Pd_as_grown/
│   │       Analysis files for unannealed, as-deposited Pd thin films. 
│   │       Includes .dat/.xy spectrum tracks and structural fit reports 
│   │       (.lst, .par, .sav, .dia).
│   │       - bkg.xy: Measured diffraction pattern from an amorphous 
│   │         as-grown sample of Pd83Si17, used as the background profile 
│   │         to determine amorphous content (full details in article).
│   │
│   └───Profex_CeO2_calibrant_example/
│           A working example showing instrument profile validation 
│           using the CeO2 calibrant within the Profex software suite.
│
├───integrated_1D_patterns/
│   │   Azimuthally integrated 1D X-ray diffraction patterns grouped 
│   │   systematically by target film composition.

│   │   - Integration_JSON.json: JSON parameter file containing the PyFAI 
│   │     workflow integration configuration and calibration metadata.
│   │   - SiN55_bkg.dat: Silicon Nitride substrate background track.
│   │
│   ├───2D_masks_for_integration/
│   │       Run-specific .edf array masks applied to remove beamstops 
│   │       or parasitic scattering like TDS from Si substrate before 
│   │		azimuthal integration.
│   │
│   ├───as_grown_samples/ & as_grown_samples_bkg/
│   │       1D profiles for unannealed reference samples. The '_bkg' folder 
│   │       contains the corresponding integrated patterns after the 
│   │       substrate background subtraction.
│   │
│   ├───CeO2/
│   │       Integrated 1D profile of the Cerium Dioxide standard.
│   │
│   └───[DKF###_Composition]/ & [DKF###_Composition]_bkg/
│           Paired folders containing the 1D spatial area scan tracks for 
│           specific film compositions (DKF409 to DKF415). Folders with 
│           the '_bkg' suffix contain the corresponding integrated 
│           patterns after the substrate background subtraction.
│
└───raw_data/
        Unprocessed, native experimental data files directly exported 
        from the beamline data acquisition systems.
        - /logs/: Master experimental run logs and metadata tracking.
        - /Pilatus/: Raw binary 2D diffraction image frames captured 
          by the Pilatus area detector during laser annealing pulses.


========================================================================
DATA FILE FORMAT DESCRIPTIONS
========================================================================
* .dat / .xy -------------- Plain text column files (2-Theta vs Intensity).
* .edf -------------------- ESRF Data Format files containing binary 2D mask arrays.
* .h5 --------------------- Hierarchical Data Format 5 file containing raw 2D arrays.
* .poni ------------------- Text file containing PyFAI geometry calibration data.
* .json ------------------- JavaScript Object Notation file containing the 
                            pyFAI calibration and azimuthal integration 
                            parameters.
* .str -------------------- Crystal structure definition files for BGMN/Profex software.
* .dia / .lst / .par / .sav Rietveld refinement tracking, parameter logs, and plot states.


========================================================================
SOFTWARE REQUIREMENTS
========================================================================
The following open-source scientific software packages were utilized to 
process and analyze this dataset:

* pyFAI (2023 version, e.g., v2023.1+) - Used for 2D diffraction image 
  calibration and azimuthal integration into 1D profiles (utilizing 
  the .poni and .json parameter files).
* Profex (v4.x used for original analysis; verified working with v5.6+) 
  Used for Rietveld refinement, phase identification, and determining 
  structural/amorphous content (utilizing the .str, .xy, and .par 
  project files).
* BGMN (integrated with Profex) --------- The underlying Rietveld refinement 
  engine executed through the Profex user interface.


========================================================================
SHARING & ACCESS INFORMATION
========================================================================
* License: Creative Commons Attribution 4.0 International (CC-BY-4.0)

How to cite this data:
Please cite both this Zenodo dataset DOI and the associated research 
publication below when using these materials.

Associated Publication:
O. Liubchenko, et al., "Ultrafast Pulsed Laser Annealing of Pd100-xSix 
Thin Films", Acta Physica Polonica A, Vol. 148, No. 3 (2025).
Publication URL: https://appol.ifpan.edu.pl/index.php/appa/article/view/148_303
Publication DOI: 10.12693/APhysPolA.148.303 