# THIS SCRIPTS INITIATES A frequency vs B-field Sweep Using Agilent VNA and American Magnetics using a serial connection
import warnings
import os

import time
import numpy as np
import cryolib.general as gen

import matplotlib
matplotlib.use('TkAgg')

import matplotlib.pyplot as plt
import matplotlib.ticker as mtick
import multiprocessing

from prettytable import PrettyTable


import vna_single_sweep as vnass    # vna_single_sweep_B will poll the magnet but has some issues
import lakeshore_temp as lakesm
import amag_ramp as amagrp

import mag_serial as mags

# SET B Field Sweep Parameters
bfield_start = 0.3      # (Tesla)
bfield_end = 0.5        # (Tesla)
bfield_step = 0.001    # (Tesla)

# Static Temperature:
measure_temp = False  # Do we actually want to measure Temperature here (Connect to Lakeshore via GPIB)?
temperature = 20e-3  # (Kelvin) Manual Temperature Record (For No Lakeshore Access)


# Folder To Save Files to:
filepath = r"C:\Users\svcp-qdm-lab\Documents\VNA\ThCaF2\ThCaF2_doped_2\scatterer_sweep_high_power"

# CSV file inside filepath containing VNA sweep/mode parameters in format:
# fcentral, fspan, bandwidth, npoints, naverages, power
runfile = r"modes.csv"

# Send error notifications to email addresses:
warn_email_list = ['maxim.goryachev@uwa.edu.au']


# Other Settings:
sweep_type = "magfield"

# Additional VNA Settings
# (GPIB Settings are now located in /cryolib/vna_xxx)
channel = "1" #VNA Channel Number


# Temperature Controller Settings
LAKE_gpib = "GPIB0::10::INSTR"
LAKE_device_id = "LSCI,MODEL370,370732,04102008"
LAKE_channel = "8"


# serial connection parameters
mag_COM = 'COM4'
mag_baud = 115200


if __name__ == '__main__':
    multiprocessing.freeze_support()
    # SCRIPT STARTS HERE
    warnings.filterwarnings('ignore', '.*GUI is implemented*') # Suppress Matplotlib warning
    filepath = os.path.normpath(filepath)  # Convert pathname to look like a normal pathname for this OS

    plt.ion()
    fig = plt.figure("VNA DOWNLOAD")
    plt.draw()

    mode_list = np.loadtxt(filepath + "\\" + runfile, dtype='f8,f8,f8,i,i,f8', delimiter=',')

    if np.size(mode_list) == 1: # In case we have only one mode
        mode_list = np.asarray([mode_list])


    # Plotting mode measurement settings as a nice table:
    dat_dtype = {
        'names': ('Fcent (Hz)', 'Fspan (Hz)', 'BW (Hz)', 'NPoints', 'NAverages', 'Power (dBm)'),
        'formats': ('f8', 'f8', 'f8', 'i', 'i', 'f8')}
    dat = np.zeros(7, dat_dtype)

    table_data = PrettyTable(dat.dtype.names)
    for row in mode_list:
        table_data.add_row(row)

    print("Loaded Settings:")
    print(table_data)


    # Starting Scan:
    bfield_nops = int(np.round(np.abs(bfield_end-bfield_start)/bfield_step, 0)) + 1
    b_vals = np.linspace(bfield_start, bfield_end, bfield_nops)
    # b_vals = np.arange(bfield_start, bfield_end + bfield_step, bfield_step) #going upwards
    #b_valsDO = np.arange(bfield_end, bfield_start - bfield_step, -1*bfield_step) #going downwards
    #b_vals = np.concatenate( (b_valsUP, b_valsDO) )
    print( b_vals )

    print("Running BField Scan over B = [" + str(bfield_start) + ", " + str(bfield_end) + "], with step = " +
        str(bfield_step) + " (" + str(len(b_vals)) + " sweeps)")

    vnass.set_module(channel, warn_email_list) # Reset VNA Module
    vnass.establish_connection()    # Establish connection to VNA

    if measure_temp:
        print("Preparing Lakeshore for active Temperature Measurement")
        lakesm.connect(LAKE_gpib, LAKE_device_id)  # Prepare lakeshore if actively measuring temperature


    # Run over b values
    # check first (for a new system)
    # the coilconstant -- is it set? COILconst? CONFigure:COILconst 1.299 kG/A
    # the unit -- FIELD:UNITS? If not "1" (for Tesla) then CONFigure:FIELD:UNITS 1
    for bfield in b_vals:
        print("Set BField to B = " + str(bfield) + " T")
        mags.ramp_to_val_until_success(mag_COM, mag_baud, bfield)  # ramp field to target
        plt.pause(0.10)  # Just wait 4 minutes to stabilize and avoid temp. rise

        sweep_n = 1  # record sweep number in filename

        # Sweep over vna modes
        for mode in mode_list:

            sweep_data = vnass.sweep(mode)  # Do a sweep with these parameters

            fcent = mode[0]
            fspan = mode[1]
            bandwidth = mode[2]
            npoints = int(mode[3])
            power = mode[4]

            if measure_temp:
                temperature = lakesm.get_temp(LAKE_channel)

            # Processing Starts here
            freq_data = gen.get_frequency_space(fcent, fspan, npoints)  # Generate list of frequencies
            ready_data = np.transpose(sweep_data)   # Get a transposed version of sweep_data for saving

            sweep_type_stamp = "swtype=" + sweep_type
            time_stamp = "time=" + "{:.1f}".format(time.time())
            temp_stamp = "temp=" + "{:.4e}".format(temperature)
            temp_static_stamp = "temp-active=" + str(measure_temp)
            power_stamp = "power=" + str(power)
            fcent_stamp = "fcent=" + str(int(fcent))
            fspan_stamp = "fspan=" + str(int(fspan))
            npoints_stamp = "npoints=" + str(npoints)
            naverages=1
            naverages_stamp = "naverages=" + str(int(naverages))
            bfield_stamp = "b=" + str(bfield)
            bandwidth_stamp = "bandwidth=" + str(bandwidth)
            sweep_n_stamp = "sweep number=" + str(sweep_n)

            filename = "vna"
            filename += "_" + sweep_type_stamp
            filename += "_" + time_stamp
            filename += "_" + sweep_n_stamp
            filename += "_" + temp_stamp
            filename += "_" + power_stamp
            filename += "_" + fcent_stamp
            filename += "_" + fspan_stamp
            filename += "_" + npoints_stamp
            filename += "_" + bfield_stamp

            filename_B = filename + "_B"

            full_filename = filepath + "\\" + filename + ".txtc"
            full_filename_B = filepath + "\\" + filename_B + ".txtc"
            LS = '\n'


            # write sweep data
            text_file = open(full_filename, "w") # saving to text file

            text_file.write("VNA_DEVICE_ID=%s%s" % (vnass.device_id, LS))
            text_file.write(sweep_type_stamp + LS)
            text_file.write(time_stamp + LS)
            text_file.write(temp_stamp + LS)
            text_file.write(temp_static_stamp + LS)
            text_file.write(power_stamp + LS)
            text_file.write(fcent_stamp + LS)
            text_file.write(fspan_stamp + LS)
            text_file.write(npoints_stamp + LS)
            text_file.write(naverages_stamp + LS)
            text_file.write(bandwidth_stamp + LS)
            text_file.write(bfield_stamp + LS)

            text_file.write("DATA>>" + LS)

            for n in ready_data:
                text_file.write("%1.6e,%1.6e%s" % (n[0], n[1], LS))

            text_file.close()

            """
            # write B data
            text_file = open(full_filename_B, "w")  # saving to text file

            text_file.write("VNA_DEVICE_ID=%s%s" % (vnass.device_id, LS))
            text_file.write(sweep_type_stamp + LS)
            text_file.write(time_stamp + LS)
            text_file.write(fcent_stamp + LS)
            text_file.write(bfield_stamp + LS)
            text_file.write(sweep_n_stamp + LS)

            text_file.write("DATA>>" + LS)

            for n in b_points:
                text_file.write("%.5f%s" % (float(n), LS))

            text_file.close()
            """


            fig.clf()
            ax = fig.add_subplot(111)
            ax.set_title("B = %.5f T, f = %.4e (%d) Hz" % (bfield, fcent, fcent), fontsize=16)
            ax.plot(freq_data, gen.complex_to_dB(sweep_data), "g")
            ax.set_ylabel('S11 [dB]')
            ax.set_xlabel('Frequency [Hz]')
            ax.xaxis.set_major_formatter(mtick.FormatStrFormatter('%2.2e'))
            plt.axis('tight')
            plt.draw()

            sweep_n += 1


    if measure_temp:
        lakesm.disconnect() # Disconnect from Lakeshore if actively measured temperature

    print("ALL VALUES RECORDED. BFIELD SCAN COMPLETE.")