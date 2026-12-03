# Data analysis

Analise the energy consumtpion of my process. I measured a 5-axis CNC milling machine, in particular the rms current of the whole machine and the rms current of the motor.

## What is reqeusted to do

1. Identify the phases of the process as in the attached [figure](~/Download/process.pdf). Produce another plot with steps indicated.
2. Calculate the apparent power:
$$
P = \sqrt{3} V_{rms} I_{rms}
$$

     where the voltage is assumed to be constant to 230V. Plot the apparent power against time.
3. Using the trapezoidal rule calculate the apparent energy. Plot it against time.
4. Calculate and plot the accumulated apparent energy
5. Put in a table (I suggest csv) the results:
  * accumulated energy of the entire process (I've just one cycle: one piece produced)
  * accumulated energy per phase and percentage of the total one
  * phase duaration and apparent power mean per phase

