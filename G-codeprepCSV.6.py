#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Thu Jul  2 12:40:40 2026

@author: rodrigosanchez
"""

from numba import njit, prange
import numpy as np
import time
import pyvista as pv
import csv
import gcode_printscan as gp
from tqdm import tqdm

# gcode_file_name = "calib_highpower_11Sep2025_rehash.txt"
# gcode_file_name = 'SWIR_Snell_QC/2026_06_08_TMT-III-21_9x9x9UC_SWIR_Snell_QC_PCONLY.txt'
    
# gcode_file_name = 'SWIR_Snell_QC/2026_06_08_TMT-III-21_9x9x9UC_SWIR_Snell_QC.txt'

gcode_file_name = "single_lines/line_a_04.txt"

# gcode_file_name = "SWIR_Kepler_bi_vis.txt"

# gcode_file_name = "SWIR_Kepler_bi.txt"

def grid_snap(arr, val):
    """O(1) solution using array spacing (assumes evenly spaced)."""
    idx = int(round((val - arr[0]) / (arr[1] - arr[0])))
    idx = max(0, min(idx, len(arr) - 1))  # clamp
    return arr[idx], idx

# ---------------------------------------------------------
# STEP 0: Read Data
# ---------------------------------------------------------
# data = []
# with open('', mode='r') as file:
#     reader = csv.reader(file)
#     header = next(reader) 
#     for row in reader:
#         # Extract: start_x, start_y, start_z, end_x, end_y, end_z
#         data.append([float(r) for r in row])
        
gcode_lines = gp.gcode_reader(gp.gcode_scanner(gcode_file_name)[1])

"""gcode_lines will be a list of lists of where each element is of the format:
Element: [ sx, sy, sz, midlist, ex, ey, ez, spd, pwr ]
Where midlist and its elements are of the formats:
Midlist: [ element1, element2, element3, ... ]
elementn: [ x, y, z, pwr ] """





# Compatibility patch for NumPy boolean changes
np.bool = bool  

# Force PyVista to generate a static image instead of a 3D pop-up for Spyder stability
pv.set_jupyter_backend('static')


# STEP 1: Create the grid space dynamically based on CSV data

# Extract all coordinates to find the true boundaries of your G-code (excluding 3 because that is our midpoint)
all_x = [row[0] for row in gcode_lines] + [row[4] for row in gcode_lines]
all_y = [row[1] for row in gcode_lines] + [row[5] for row in gcode_lines]
all_z = [row[2] for row in gcode_lines] + [row[6] for row in gcode_lines]

# Add padding so the boundary doesn't clip against the edge of the mesh
padding = 5.25
x_min, x_max = min(all_x) - padding, max(all_x) + padding
y_min, y_max = min(all_y) - padding, max(all_y) + padding
z_min, z_max = min(all_z) - padding, max(all_z) + padding

# Use a finer resolution (pr) since the physical scale of the object is small
pixel_ratio = pr = .05

x = np.arange(x_min, x_max, pr)
y = np.arange(y_min, y_max, pr)
z = np.arange(z_min, z_max, pr)
X, Y, Z = np.meshgrid(x, y, z, indexing='ij')


# STEP 2: Parameters & Path Setup

# Scaled down the Gaussian beam size and cutoff to match the smaller coordinates
a, b, c, d = 0.4, 0.5, 1.0, 1.0
cutoff_radius = 1.5  

nodes_list = []
point_spacing = pr  # Distance between generated points along the G-code segments

# Translate the start/end line segments into discrete points for the Numba engine
for row in gcode_lines:
    sx, sy, sz, ex, ey, ez = row[0], row[1], row[2], row[4], row[5], row[6]
    
    # Calculate segment length
    dist = np.sqrt((ex-sx)**2 + (ey-sy)**2 + (ez-sz)**2)
    
    if dist == 0:
        nodes_list.append((sx, sy, sz, row[8]))
        continue
    
    #grid_snap(arr, val) = arr[idx], idx
    
    
    # Interpolate points along the line segment
    num_points = max(2, int(dist / point_spacing))
    
    t_grid = [ i / (num_points - 1) for i in range(num_points) ]
    
    x_grid = [ sx + t * (ex - sx) for t in t_grid ]
    y_grid = [ sy + t * (ey - sy) for t in t_grid ]
    z_grid = [ sz + t * (ez - sz) for t in t_grid ]
    
    p_changes = [ (grid_snap(x_grid, m[0]),
                   grid_snap(y_grid, m[1]),
                   grid_snap(z_grid, m[2]) ) for m in row[3]]
    
    
    for i in range(num_points):
        t = i / (num_points - 1)
        nodes_list.append((
            sx + t * (ex - sx),
            sy + t * (ey - sy),
            sz + t * (ez - sz),
            row[7],
            row[8]
        ))
"""
def grid_snap(arr, val):
   
    
   
    return arr[idx], idx
"""

# Convert to a fast-lookup 2D NumPy array for Numba compatibility
source_nodes = np.array(nodes_list)
if source_nodes.ndim == 1:
    source_nodes = np.expand_dims(source_nodes, axis=0)
"""
I need to make a system of variables where certain text will only print if start/end line segments 
are calculated first and not again
Moreover, I need to include the actual laser simulation for-loop drawing ocurring after this initial
segment is built
"""
# STEP 3: Numba JIT Compiled Engine (Fast Parallel Loops)

print(f"Tracking {source_nodes.shape[0]} points over grid shape {X.shape}...\n")



#array thats only as big as we need it to be goes here


"""
distance = np.sqrt(dx*dx + dy*dy + dz*dz)

if distance <= cutoff_radius:
    val = np.exp(-(
        (dx**2 / a**2) + 
        (dy**2 / b**2) + 
        (dz**2 / c**2)
    ))

"""


""" #used for matrix

x = np.arange(x_min, x_max, pr)
y = np.arange(y_min, y_max, pr)
z = np.arange(z_min, z_max, pr)
X, Y, Z = np.meshgrid(x, y, z, indexing='ij')

"""
def generate_dosage(spd, pwr, cutoff_intensity = 0.03):
    

#below, intensity will be cut off and above will be kept
#not using num nodes because thats essentially our points to drag to

    px = 0
    py = 0
    pz = 0
    current_intensity = 1.0 * pwr

# print(f"cutoff_intensity={cutoff_intensity},\t current_intensity={current_intensity}")


    pn = [ px, py, pz ]
    n_minimum = [ 0, 0, 0 ]
    n_maximum = [ 0, 0, 0 ]



    print("loop start!\n")
    
    for n in tqdm(range(3)):
        print(f"n : {n}")
        pn[0] = 0
        pn[1] = 0
        pn[2] = 0
        current_intensity = 1.0 * pwr
        # print(f"current_intensity : {current_intensity}")
        # print(f"cutoff_intensity : {cutoff_intensity}")
        while current_intensity > cutoff_intensity:
            # print("------------------------")
            # print(f"current_intensity : {current_intensity}")
            # print(f"pn[{n}] : {pn[n]}")
            pn[n] -= pr
            current_intensity = d*(50.0/spd)*pwr*(np.exp(-((pn[0]**2 / a**2) + (pn[1]**2 / b**2) + (pn[2]**2 / c**2))))
        #     print(f"current_intensity : {current_intensity}")
        #     print(f"pn[{n}] : {pn[n]}")
        # print(f"pn[{n}] : {pn[n]}")
        n_minimum[n] = pn[n] * 1.0
        print(f"n_minimum[{n}] : {n_minimum[n]}")
        
        
        pn[0] = 0
        pn[1] = 0
        pn[2] = 0
        current_intensity = 1.0 * pwr
        
     
        
        print(f"current_intensity : {current_intensity}")
        print(f"cutoff_intensity : {cutoff_intensity}")
        while current_intensity > cutoff_intensity:
            
            pn[n] += pr
            current_intensity = d * (50.0/spd) * pwr * np.exp(-((pn[0]**2 / a**2) + (pn[1]**2 / b**2) + (pn[2]**2 / c**2)))
            
                       
                           
                       
                       
            
        n_maximum[n] = pn[n] * 1.0
        print(f"n_maximum[{n}] : {n_maximum[n]}")
    
    """ #used for matrix
    
    x = np.arange(x_min, x_max, pr) #want min and max, pr is some increment value
    y = np.arange(y_min, y_max, pr)
    z = np.arange(z_min, z_max, pr)
    X, Y, Z = np.meshgrid(x, y, z, indexing='ij')
    
    """ #numpy function that elegantly fills an array accordng to an equation that acts on a function on the x y and z coords
    #give us array of intensity
    
    
    psf_x = np.arange(n_minimum[0], n_maximum[0], pr)
    psf_y = np.arange(n_minimum[1], n_maximum[1], pr)
    psf_z = np.arange(n_minimum[2], n_maximum[2], pr)
    psf_X, psf_Y, psf_Z = np.meshgrid(psf_x, psf_y, psf_z, indexing='ij')
    
    #THIS IS THE POINT SPREAD -----------------------------------------------------------
    
    psf_I = d * (50.0/spd) * pwr * np.exp(-((psf_X**2 / a**2) + (psf_Y**2 / b**2) + (psf_Z**2 / c**2)))
    psf_I2 = psf_I * psf_I

    print(f"psf_I.shape : {psf_I.shape}")
    
    return psf_I2


psf_I2 = generate_dosage(50.0, 1.0)

#These are the index widths of the PSFs
psf_wx1 = int(psf_I2.shape[0]/2)
psf_wx2 = psf_I2.shape[0] - int(psf_I2.shape[0]/2)
print(f"psf_wx1 : {psf_wx1} | {type(psf_wx1)}")
print(f"psf_wx2 : {psf_wx2} | {type(psf_wx2)}")

psf_wy1 = int(psf_I2.shape[1]/2)
psf_wy2 = psf_I2.shape[1] - int(psf_I2.shape[1]/2)
print(f"psf_wy1 : {psf_wy1} | {type(psf_wy1)}")
print(f"psf_wy2 : {psf_wy2} | {type(psf_wy2)}")

psf_wz1 = int(psf_I2.shape[2]/2)
psf_wz2 = psf_I2.shape[2] - int(psf_I2.shape[2]/2)
print(f"psf_wz1 : {psf_wz1} | {type(psf_wz1)}")
print(f"psf_wz2 : {psf_wz2} | {type(psf_wz2)}")

print("ASDFGFASDFGASDFG")


"""
def grid_snap(arr, val):
    idx = int(round((val - arr[0]) / (arr[1] - arr[0])))
    idx = max(0, min(idx, len(arr) - 1))  # clamp go back to in case of emergency!!!
    return arr[idx], idx #the number and its start
"""







#Added code 8/5 ---------------------------
print("run_simulation start!")
def measure_pyvista_mesh_dimensions(mesh):
    """
    Measures line dimensions directly from a PyVista contour mesh.
    """
    xmin, xmax, ymin, ymax, zmin, zmax = mesh.bounds
    
    width_x = xmax - xmin
    width_y = ymax - ymin
    width_z = zmax - zmin

    print(f"X Width : {width_x:.4f}") #rounding to the 4th place
    print(f"Y Width : {width_y:.4f}")
    print(f"Z Height: {width_z:.4f}")
    
    return width_x, width_y, width_z



@njit(parallel=True)
def run_simulation(X, Y, Z, source_nodes, cutoff_radius, a, b, c):
    total_field = np.zeros_like(X)
    nx, ny, nz = X.shape
    num_nodes = source_nodes.shape[0]
    
    for n in prange(num_nodes):
        node_x = source_nodes[n, 0]
        
        node_y = source_nodes[n, 1]
        
        node_z = source_nodes[n, 2]
        
        
        place_x = int(round((node_x - x[0]) / (x[1] - x[0])))
        place_y = int(round((node_y - y[0]) / (y[1] - y[0]))) 
        place_z = int(round((node_z - z[0]) / (z[1] - z[0]))) 
        
        # print(f"""a
        #       total_field[{place_x - psf_wx1} : {place_x + psf_wx2},
        #                   {place_y - psf_wy1} : {place_y + psf_wy2},
        #                   {place_z - psf_wz1} : {place_z + psf_wz2}] += psf_I
        #       """)
              
        # print(total_field[place_x - psf_wx1 : place_x + psf_wx2, place_y - psf_wy1 : place_y + psf_wy2, place_z - psf_wz1 : place_z + psf_wz2].shape)
        # print(psf_I2.shape)
        total_field[place_x - psf_wx1 : place_x + psf_wx2, place_y - psf_wy1 : place_y + psf_wy2, place_z - psf_wz1 : place_z + psf_wz2] += psf_I2 #SPECIFIC PLACE WHERE PSF_WX1 IS FUNKY
    
    return total_field

def get_unique_pwr_spd_values_sorted(data):
    """
    Extract and return sorted unique pwr values.
    """
    unique_pwr_spd = set()
    
    for element in data:
        unique_pwr_spd.add((element[7], element[8]))
        unique_pwr_spd.update((element[7], mid[3]) for mid in element[3])
    
    return sorted(unique_pwr_spd)

gcode_pwr_spd_combos = get_unique_pwr_spd_values_sorted(gcode_lines)
dose_array = {}
for (s, p) in gcode_pwr_spd_combos:
    dose_array[(s, p)] = generate_dosage(s, p)

# def run_simulation2(gcode_lines):
#     for g in gcode_lines:
#         if len(g[3]) == 0:
            
#             midsection = np.repeat(midslice[np.newaxis,:,:],n_copies,axis=0)
    


# STEP 4: Execution & Timing Profiler
print("Compiling and running Numba simulation...\n")
time_start = time.perf_counter()

total_field = run_simulation(X, Y, Z, source_nodes, cutoff_radius, a, b, c)
time_end = time.perf_counter()
print(f"\nSimulation took {time_end - time_start:.6f} seconds to execute.\n")


print("####################")
for k in range(3):
    print(f"Attempt {k}:")
    # STEP 4: Execution & Timing Profiler
    print("Compiling and running Numba simulation...\n")
    time_start = time.perf_counter()
    
    total_field = run_simulation(X, Y, Z, source_nodes, cutoff_radius, a, b, c)
    time_end = time.perf_counter()
   
    print(f"\nSimulation took {time_end - time_start:.6f} seconds to execute.\n")

print(f"pr = {pr}")
print(f"gcode_filename = {gcode_file_name}")

# STEP 5: Package Data for PyVista
print("A")
grid = pv.ImageData()
print("B")
grid.dimensions = X.shape
print("c")
grid.origin = (x[0], y[0], z[0])
print("D")
grid.spacing = (x[1]-x[0], y[1]-y[0], z[1]-z[0])
print("E")
grid.point_data["intensity"] = total_field.flatten(order="F")
print("F")



# Generate the 3D thermal contour mesh
# Note: You may need to tweak the [0.5] isosurface value depending on visual preference
egg_surface = grid.contour([7.5], scalars="intensity", progress_bar = True)

measure_pyvista_mesh_dimensions(egg_surface)

# STEP 6: Render in Spyder Plotter Window

plotter = pv.Plotter(notebook=True)
plotter.add_mesh(egg_surface, color='gold', smooth_shading=True)

# Added axes so you can see your specific coordinates mapped in the 3D space
plotter.show_axes() 
plotter.show_grid()
plotter.show()