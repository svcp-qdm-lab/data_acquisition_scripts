import serial
import matplotlib.pyplot as plt
import multiprocessing


### Sending and Receiving ###
def ser_send_rec(ser, command):
    # Send a command
    ser.write(command.encode())

    # Read the response
    response = ser.readline().decode()
    return response

def ser_send(ser, command):
    # Send a command
    ser.write(command.encode())



### Serial established functions ###
def get_state(ser):
    state = int(ser_send_rec(ser, 'STATE?;'))
    return state


def get_field(ser):
    field = ser_send_rec(ser, "FIELD:MAGnet?;")
    return field


def set_field(ser, field):
    #print("CONFigure:FIELD:TARGet " + str(field) + ";")
    ser_send(ser, 'CONFigure:FIELD:TARGet ' + str(field) + ';')
    ser_send(ser, "RAMP;")


def enter_pmode_ser(ser):
    # Get the pswitch cooling time
    cooltime = int(ser_send_rec(ser, "PSwitch:CoolTIME?;"))
    # Wait extra 2 s
    cooltime += 2

    # Get pswitch state
    psw_state = int(ser_send_rec(ser, 'PSwitch?;'))

    # If on, turn it off. Otherwise leave it off
    if (psw_state == 1):
        # Turn off the pswitch heater
        ser_send(ser, "PSwitch 0;")
        # Wait for the pswitch heater to cool down
        print("PSwtich cooling down for " + str(cooltime) + " s")
        for i in range(cooltime):
            print(str(cooltime - i) + ' s left')
            plt.pause(1)
        
        print("PSwitch heater is turned off")
    else:
        print("PSwitch heater is already off")


def exit_pmode_ser(ser):
    # Get the pswitch heating time
    heattime = int(ser_send_rec(ser, "PSwitch:HeatTIME?;"))
    # Wait extra 2 s
    heattime += 2

    # Get pswitch state
    psw_state = int(ser_send_rec(ser, 'PSwitch?;'))

    # If off, turn it on. Otherwise leave it on
    if psw_state == 0:
        # Turn on the pswitch heater
        ser_send(ser, "PSwitch 1;")

        # Wait for the pswitch heater to heat up
        print("PSwtich heating up for " + str(heattime) + "s")
        for i in range(heattime):
            print(str(heattime - i) + ' s left')
            plt.pause(1)
        
        print("PSwitch heater is turned on")
    else:
        print("PSwitch heater is already on")



### Serial unestablished functions ###
def enter_pmode(COMport, brate):
    # Set up the serial connection
    ser = serial.Serial(COMport, brate)

    enter_pmode_ser(ser)

    # Close the connection
    ser.close()
    

def exit_pmode(COMport, brate):
    # Set up the serial connection
    ser = serial.Serial(COMport, brate)

    exit_pmode_ser(ser)

    # Close the connection
    ser.close()


def ramp_to_val(COMport, brate, target_field):
    # Set up the serial connection
    ser = serial.Serial(COMport, brate)

    # Get pswitch state
    psw_state = int(ser_send_rec(ser, 'PSwitch?;'))

    # Make sure PSwitch is on before ramping
    if psw_state == 0:
        exit_pmode_ser(ser)
    else:
        pass
    
    set_field(ser, target_field) # Ramp field to target

    state = 1  # Ramping state
    time_step = 0.5  # Time step to query magnet state

    while (state != 2):
        plt.pause(time_step)
        state = get_state(ser)    # Check Ramping Progress
        field = get_field(ser)
        print('B Field [%d]: %s\r' % (state, field), end="")

    print('B Field reached: %s' % field)

    # Close the connection
    ser.close()


def ramp_to_val_ice_spice(COMport, brate, target_field):
    # Set up the serial connection
    ser = serial.Serial(COMport, brate)

    # # Get pswitch state
    # psw_state = int(ser_send_rec(ser, 'PSwitch?;'))

    # # Make sure PSwitch is on before ramping
    # if psw_state == 0:
    #     exit_pmode_ser(ser)
    # else:
    #     pass
    
    set_field(ser, target_field) # Ramp field to target

    state = 1  # Ramping state
    time_step = 0.5  # Time step to query magnet state

    while (state != 2):
        plt.pause(time_step)
        state = get_state(ser)    # Check Ramping Progress
        field = get_field(ser)
        print('B Field [%d]: %s\r' % (state, field), end="")

    print('B Field reached: %s' % field)

    # Close the connection
    ser.close()


def get_field_val(COMport, brate):
    # Set up the serial connection
    ser = serial.Serial(COMport, brate)  # Adjust the port and baud rate as needed

    # Send a command
    command = "FIELD:MAGnet?;"
    ser.write(command.encode())

    # Read the response
    response = ser.readline().decode()
    print(response)

    # Close the connection
    ser.close()


def get_state_val(COMport, brate):
    # Set up the serial connection
    ser = serial.Serial(COMport, brate)  # Adjust the port and baud rate as needed

    # Get state of magnet
    state = int(ser_send_rec(ser, 'STATE?;'))
    print(state)

    # Close the connection
    ser.close()


def send_quick_command(COMport, brate, command):
    # Set up the serial connection
    ser = serial.Serial(COMport, brate)  # Adjust the port and baud rate as needed

    # Send and receive command
    resp = ser_send_rec(ser, command)
    print(resp)

    # Close the connection
    ser.close()


def ramp_to_val_until_success(com_port, baud_rate, target_field, ice_spice=False, timeout=60):
    """
    Spawn a process to ramp; if it exceeds timeout, terminate and retry indefinitely.
    """
    attempt = 1
    while True:
        if ice_spice:
            proc = multiprocessing.Process(
                target=ramp_to_val_ice_spice,
                args=(com_port, baud_rate, target_field)
            )
        else:
            proc = multiprocessing.Process(
                target=ramp_to_val,
                args=(com_port, baud_rate, target_field)
            )
        proc.start()
        proc.join(timeout)
        if proc.is_alive():
            proc.terminate()
            proc.join()
            print(f"[Attempt {attempt}] Timeout after {timeout}s. Retrying...")
            attempt += 1
        else:
            print(f"Ramped to {target_field} T successfully on attempt {attempt}.")
            break