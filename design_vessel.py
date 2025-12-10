import numpy as np
import pandas as pd
# Suppress pandas output
pd.set_option('display.max_columns', None)
pd.set_option('display.max_rows', None)
pd.set_option('display.width', None)
pd.set_option('display.max_colwidth', None)

from scipy import integrate
import logging
import sys

import help_tools

logger = logging.getLogger('design')
logger_ref = logging.getLogger('ref')

pi = np.pi

#************************************************************************
# Define an Vessel Properties Class
#************************************************************************
class VesselProperties:
    def __init__(self):
        self.name = "Generic tank"
        self.V_hydrogen = 50
    
    def export_xlsx(self, path, wound_layup):

        if wound_layup == 1:
            data = {
                'Variable': ['Name', 'Gravimetric Density', 'Gravimetric Density iso', 'Pressure (NWP)', 'S', 
                            'Mass of Hydrogen', 'Mass of CFRP', 'Mass of CFRP iso', 'Mass of Liner', 
                            'Mass of BOP', 'Mass of Vessel', 'Mass of Vessel iso', 'Volume of Hydrogen',
                            'CFRP efficiency'],
                'Unit' : ['[-]','[%]','[%]','[MPa]', '[-]','[kg]','[kg]','[kg]','[kg]',
                        '[kg]','[kg]','[kg]','[l]','[%]'],
                'Value': [self.name, self.gravim_density, self.gravim_density_iso, self.p_nwp, self.S, 
                        self.m_hydrogen, self.m_cfrp, self.m_cfrp_iso, self.m_liner, 
                        self.m_BOP, self.m_vessel, self.m_vessel_iso, self.V_hydrogen,
                        self.cfrp_efficiency]
            }
        else:
            data = {
                'Variable': ['Name', 'Gravimetric Density iso', 'Pressure (NWP)', 'S', 'Mass of Hydrogen', 
                            'Mass of CFRP iso', 'Mass of Liner', 'Mass of BOP', 'Mass of Vessel iso', 'Volume of Hydrogen'],
                'Unit' : ['[-]','[%]','[MPa]', '[-]','[kg]','[kg]','[kg]','[kg]','[kg]','[l]'],
                'Value': [self.name, self.gravim_density_iso, self.p_nwp, self.S, self.m_hydrogen, 
                        self.m_cfrp_iso, self.m_liner, self.m_BOP, self.m_vessel_iso, self.V_hydrogen]
            }

        # Add a_b_ratio to the data if it exists
        if hasattr(self, 'a_b_ratio'):
            data['Variable'].append('a/b ratio')
            data['Unit'].append('[-]')
            data['Value'].append(self.a_b_ratio)
            data['Variable'].append('a')
            data['Unit'].append('[mm]')
            data['Value'].append(self.a)
            data['Variable'].append('b')
            data['Unit'].append('[mm]')
            data['Value'].append(self.b)

        df = pd.DataFrame(data)

        df.to_excel(path, index=False)


    ## Input in cm^3 and g/cm^3
    def _mass_component(self,V_total,rho):

        ### m_component in kg
        m_component = V_total * rho / 1000
        
        return m_component

    ## Calculation of hydrogen density to be implemented
    def _hydrogen_density(self,p_nwp):
        if p_nwp == 70:
            
            # rho in kg/L
            rho_hydrogen_nwp = 0.04173

        else:
            # rho in kg/L
            rho_hydrogen_nwp = 0.04173

            logger.warning("No calculation of hydrogen density in vessel properties class possible yet. Value for p_nwp = 70 MPa is used. Will influence calculated value of gravimetric storage density.")

        return rho_hydrogen_nwp
    
    def evaluate(self, vessel_object, rho_liner, rho_cfrp):

        # Edwin: Vesselproperties Volumen nicht 2x nehmen, da der gesamte Behälter betrachtet wird
        
        self.name = vessel_object.name
        self.p_nwp = vessel_object.p_nwp
        self.S = vessel_object.S
        self.m_BOP = vessel_object.m_BOP
        z_i_cfrp = vessel_object.z_i_cfrp
        r_i_cfrp = vessel_object.r_i_cfrp
        z_i_liner = vessel_object.z_i_liner
        r_i_liner = vessel_object.r_i_liner
        z_o_iso = vessel_object.z_o_iso
        r_o_iso = vessel_object.r_o_iso

        if hasattr(vessel_object, 'a_b_ratio'):
            self.a_b_ratio = vessel_object.a_b_ratio
            self.a = vessel_object.a
            self.b = vessel_object.b

        rho_hydrogen = self._hydrogen_density(vessel_object.p_nwp)
        V_hydrogen = 0
        
        for i in range(len(z_i_liner)-1):
            V_hydrogen_segment = help_tools.truncated_cone_volume(z_i_liner[i],z_i_liner[i+1],r_i_liner[i],r_i_liner[i+1])
            ## V hydrogen conversion from mm^3 in dm^3
            V_hydrogen += V_hydrogen_segment / 1e6

        self.V_hydrogen = 2 * V_hydrogen

        ## V_total in cm^3
        ## z_o and r_o describes half the vessel -> multiplication by 2
        V_cfrp_iso = 2 * help_tools.volume_shell(z_i_cfrp,r_i_cfrp,z_o_iso,r_o_iso) / 1000

        ## z_i_cfrp, r_i_cfrp describes the outer geometry of the liner
        ## z_i_liner and r_i_liner describes half the vessel -> multiplication by 2
        V_liner = help_tools.volume_shell(z_i_liner,r_i_liner,z_i_cfrp,r_i_cfrp) * 2 / 1000
        
        ## in kg
        self.m_liner = self._mass_component(V_liner, rho_liner)
        self.m_cfrp_iso = self._mass_component(V_cfrp_iso, rho_cfrp)
                
        ### in kg
        self.m_hydrogen = self.V_hydrogen * rho_hydrogen
        self.m_vessel_iso = self.m_cfrp_iso + self.m_liner + self.m_hydrogen + self.m_BOP
        
        # gravim_density in %
        self.gravim_density_iso = self.m_hydrogen / self.m_vessel_iso * 100

        if vessel_object.wound_layup == 1:
            z_o_cfrp = vessel_object.z_o_cfrp
            r_o_cfrp = vessel_object.r_o_cfrp
            ## V_total in cm^3
            ## z_o and r_o describes half the vessel -> multiplication by 2
            V_cfrp = 2 * help_tools.volume_shell(z_i_cfrp,r_i_cfrp,z_o_cfrp,r_o_cfrp) / 1000
            self.m_cfrp = self._mass_component(V_cfrp, rho_cfrp)

            self.m_vessel = self.m_cfrp + self.m_liner + self.m_hydrogen + self.m_BOP
            # gravim_density in %
            self.gravim_density = self.m_hydrogen / self.m_vessel * 100

            self.cfrp_efficiency = self.m_cfrp_iso / self.m_cfrp * 100

            self.V_cfrp = V_cfrp

#************************************************************************
#	**Define a Vessel Class
#************************************************************************
class Vessel:
    def __init__(self):
        self.name = "Generic tank"
        self.geometry_type = "Generic geometry type"
        self.p_nwp = 70
        self.S = 1.5
        self.z = np.array([])
        self.r = np.array([])
        self.n_layer = np.array([], dtype=int)
        self.z_i_liner = np.array([])
        self.r_i_liner = np.array([])
        self.multi_layer = np.array([])
        self.lamb_ref = np.array([])
        self.m_BOP = 0.0
        self.r_B = 0.0
        self.analysis_layups = np.array([])
        self.design_forces = np.array([])

    # Edwin: config_vessel_geometry kein Input, sondern z,r
    def define(self, config_vessel_parameter, z, r, config_calculation_parameter, config_sub_components=None,
              liner=None, manufacturing=None, optimisation=None, variation_name=None, path_database_design_config_vessel_geometry=None):
        """
        Define vessel parameters based on separate configuration dictionaries.
        
        Parameters:
        -----------
        config_vessel_parameter : dict
            Dictionary containing vessel parameters (mode, name, etc.)
        config_vessel_geometry : dict
            Dictionary containing vessel geometry parameters
        config_calculation_parameter : dict
            Dictionary containing calculation parameters
        liner : LinerProperties, optional
            Liner material properties
        manufacturing : ManufacturingProperties, optional
            Manufacturing constraints
        optimisation : OptimisationSettings, optional
            Optimisation parameters
        path_database_design_config_vessel_geometry : Path, optional
            Path to vessel geometry database
        """
        self.variation_name = variation_name
        # Basic vessel parameters from config_vessel_parameter
        self.mode = config_vessel_geometry['mode']
        self.material_model = config_calculation_parameter['material_model']
        self.p_nwp = config_vessel_parameter['p_nwp']
        self.S = config_vessel_parameter['S']

        #### Edwin: Logik Fallunterscheidung entfernen, nurnoch importierte Geometrien

        # if self.mode == 'entire_vessel':

        #     self.wound_layup = config_calculation_parameter['wound_layup']
        #     self.m_BOP = config_sub_components['m_BOP']
        #     self.r_B = config_sub_components['r_B']
        #     self.geometry_type = config_vessel_geometry['geometry_type']
                        
        #     if self.geometry_type == 'import':
        #         self.path = path_database_design_config_vessel_geometry / config_vessel_geometry['file']
            
        #     elif self.geometry_type == 'ellipsoid':
        #         self.r0 = config_vessel_geometry['r0']
        #         self.geometry_mode = config_vessel_geometry['geometry_mode']
        #         if self.geometry_mode == 'given_volume':
        #             self.a_b_ratio = config_vessel_geometry['a_b_ratio']
        #             self.V = config_vessel_geometry['V']
        #         elif self.geometry_mode == 'given_axes':
        #             self.a = config_vessel_geometry['a']
        #             self.b = config_vessel_geometry['b']

        #     elif self.geometry_type == 'sphere':
        #         self.radius = config_vessel_geometry['radius']
        #         self.r0 = config_vessel_geometry['r0']
        #     else:
        #         logger.error(f"Unknown geometry type: {self.geometry_type}")

        # Process calculation parameters
        if config_calculation_parameter:
            self.dz = config_calculation_parameter['dz']
        
        # Store references to other objects
        self.liner = liner
        self.manufacturing = manufacturing
        self.optimisation = optimisation
        
        # Calculate geometry and keep it in the vessel object
        # self.get_z_r(optimisation.n_idx)

        self.z_i_cfrp   = z
        self.r_i_cfrp   = r

        # Calculate liner geometry if we have all necessary parameters
        self.z_i_liner, self.r_i_liner = self._outer_contour_array(
            self.z_i_cfrp, self.r_i_cfrp, -np.ones_like(self.z_i_cfrp) * liner.t_liner)
        # Ensure r_i_liner is not smaller than r_i_cfrp[0]
        self.r_i_liner = np.maximum(self.r_i_liner, self.r_i_cfrp[0] + 0.0000001)

        # elif self.mode == 'single_layup':
        #     self.R_i = config_vessel_geometry['R_i']
        #     self.n_layer = config_vessel_geometry['n_layer']

    def define_full_vessel_from_halves(self, vessel_halves):

        # Edwin: Rechte Hälfte wieder zurück drehen (vessel_halves[1]) und mit linker Hälfte zusammenfügen
        # für z_i_cfrp, r_i_cfrp, z_i_liner, r_i_liner, z_o_cfrp,r_o_cfrp,z_o_iso,r_o_iso, alle Variablen die in VesselProperties vorkommen

        # vessel_halves[0].z_i_liner und vessel_halves[1].z_i_liner zusammenfügen zu z_i_liner

        # z_i_liner = 
        # r_i_liner = 

        pass



    def single_layup(self, composite):
        """
        Define a generic symmetric layup for analysis purposes.
        Creates a standard +/-57° layup with even thickness distribution.
        """

        n_plys = 2 * self.n_layer
        
        # Create layup array with shape (1, n_layer, 2)
        # First dimension: single coordinate
        # Second dimension: ply number
        # Third dimension: [angle, thickness]
        self.analysis_layups.resize((1, n_plys, 2), refcheck=False)
        self.analysis_layups.fill(np.nan)
        
        # Set uniform thickness for all plies
        # Value in mm
        # self.analysis_layups[0, :, 1] = 2.0
        
        # Calculate membrane forces in N/mm
        N_long = self.S * self.p_nwp * self.R_i / 2
        N_circ = self.S * self.p_nwp * self.R_i
        
        # Store forces for analysis
        self.design_forces.resize((1, 2), refcheck=False)
        self.design_forces[0, 0] = N_long
        self.design_forces[0, 1] = N_circ

        if self.material_model == 'orthotropic':
            E1 = composite.E11
            E2 = composite.E22
            niu12 = composite.niu12
            niu21 = E2 / E1 * niu12
            
            # Normalized stiffness parameters
            E1 = E1 / (1 + niu21)
            E2 = E2 / (1 + niu12)
            
            # Stiffness ratio
            s = E2 / E1
            
            # Calculate stress ratio (omega) for cylindrical section
            # For cylindrical section: R2/R1 approaches infinity
            # N_circ/N_long = 2 for cylinder
            omega = 2.0
            
            # Calculate optimal fiber angle using Vasiliev formula
            # phi = arccos(sqrt((1 - omega*s)/(omega*t + t))) where t = 1-s
            t = 1 - s
            sqrt_arg = (1 - omega * s) / (omega * t + t)
            
            # Ensure argument is valid (non-negative)
            sqrt_arg = max(sqrt_arg, 0)
            
            # Calculate optimal angle in degrees
            phi = np.arccos(np.sqrt(sqrt_arg))

        elif self.material_model == 'monotropic':
            phi = np.arctan(np.sqrt(2))

        phi = phi * 180 / np.pi

        logger.debug(f"Calculating h: S={self.S}, p_nwp={self.p_nwp}, R={self.R_i}, composite.R11t={composite.R11t}")
        h = 3 * self.S * self.p_nwp * 2 * self.R_i / (4 * composite.R11t)
        logger.debug(f"Calculated h: {h}")
        h_ply = h / n_plys

        self.analysis_layups[0, 0::2, 0] = phi
        self.analysis_layups[0, 1::2, 0] = -phi

        self.analysis_layups[0, :, 1] = h_ply

    def get_z_r(self, n_idx = None):

        logger.debug('Entering get_z_r()')
        logger.debug(f'self.geometry_type = {self.geometry_type}')

        if self.geometry_type == 'ellipsoid':
            self.z_i_cfrp, self.r_i_cfrp = self._calculate_ellipsoid(n_idx)
        elif self.geometry_type == 'sphere':
            self.z_i_cfrp, self.r_i_cfrp = self._calculate_sphere(n_idx)
        elif self.geometry_type == 'import':
            self.z_i_cfrp, self.r_i_cfrp = self._import_geometry()

    def export_xlsx(self, path):
        # Create a dictionary to hold all column data
        data_dict = {
            'z': self.z_interp,
            '0_r': self.r_interp[0,:],
            'N_long': self.N_long_interp,
            'N_circ': self.N_circ_interp
        }
        
        # Add all layer-specific columns at once
        for j in range(1, self.n_layer_max + 1):
            data_dict[f'{j}_lamb'] = self.lamb_plot_interp[j,:]
            data_dict[f'{j}_r'] = self.r_interp[j,:]
            data_dict[f'{j}_phi'] = self.phi_wound_interp[j,:]
            data_dict[f'{j}_t'] = self.t_wound_interp[j,:]
        
        # Create DataFrame from the complete dictionary
        df_interp = pd.DataFrame(data_dict)
        
        # Create a list of all lambda columns
        columns_lambda = [f'{j}_lamb' for j in range(1, self.n_layer_max + 1)]
        
        # Create a list of all non-lambda columns
        columns_non_lambda = df_interp.columns.difference(columns_lambda)
        
        # Replace 0 with NaN in the non-lambda columns
        df_interp[columns_non_lambda] = df_interp[columns_non_lambda].replace(0, np.nan)
        
        df_interp.to_excel(path)

    def export_xlsx_raw(self, path):
        # Create a dictionary to hold all column data
        data_dict = {
            '0_z': self.z[0,:],
            '0_r': self.r[0,:],
            'N_long': self.N_long,
            'N_circ': self.N_circ
        }
        
        # Add all layer-specific columns at once
        for j in range(1, self.n_layer_max + 1):
            data_dict[f'{j}_lamb'] = self.lamb_plot[j,:]
            data_dict[f'{j}_z'] = self.z[j,:]
            data_dict[f'{j}_r'] = self.r[j,:]
            data_dict[f'{j}_phi'] = self.phi_wound[j,:]
            data_dict[f'{j}_t'] = self.t_wound[j,:]
        
        # Create DataFrame from the complete dictionary
        df_raw = pd.DataFrame(data_dict)
        
        # Identify all columns that are not lambda
        columns_except_lambda = [col for col in df_raw.columns if 'lamb' not in col]
        
        # Replace all 0 values with NaN in non-lambda columns
        df_raw[columns_except_lambda] = df_raw[columns_except_lambda].replace(0, np.nan)
        
        df_raw.to_excel(path)

    def _interpolate_values(self):

        self.z_interp = np.arange(min(self.z_i_cfrp),max(self.z_i_cfrp), self.dz)

        n_idx_interp = len(self.z_interp)

        self.r_interp = np.zeros([self.n_layer_max + 1, n_idx_interp])
        self.phi_wound_interp = np.zeros([self.n_layer_max + 1, n_idx_interp])
        self.t_wound_interp = np.zeros([self.n_layer_max + 1, n_idx_interp])
        self.lamb_plot_interp = np.zeros([self.n_layer_max + 1,n_idx_interp])
        self.N_long_interp = np.zeros([n_idx_interp])
        self.N_circ_interp = np.zeros([n_idx_interp])

        self.N_long_interp = np.interp(self.z_interp, self.z[0,:], self.N_long)
        self.N_circ_interp = np.interp(self.z_interp, self.z[0,:], self.N_circ)
        

        for j in range(0,self.n_layer_max + 1):
            self.r_interp[j,:] = np.interp(self.z_interp, self.z[0,:], self.r[j,:])
            self.phi_wound_interp[j,:] = np.interp(self.z_interp, self.z[0,:], self.phi_wound[j,:])
            self.t_wound_interp[j,:] = np.interp(self.z_interp, self.z[0,:], self.t_wound[j,:])
            self.lamb_plot_interp[j,:] = np.interp(self.z_interp, self.z[0,:], self.lamb_plot[j,:])

    def _calculate_ellipsoid(self, n_idx):

        if self.geometry_mode == 'given_volume':
            self.b = (3 * self.V * 1E6 / (4 * np.pi * self.a_b_ratio)) ** (1/3)
            self.a = self.a_b_ratio * self.b

        logger.debug(f'a = {self.a}, b = {self.b}')

        # Define the z-array
        z = np.linspace(-self.a,0,num = n_idx)
        # Calculate r for ellipsoid
        r = np.sqrt(self.b**2 *(1-z**2/self.a**2))
        
        # Identify index for the dome opening
        idx_r0_l = np.argmin(np.absolute(r-self.r0))        
        z = z[idx_r0_l:]
        r = r[idx_r0_l:]

        return z, r

    def _calculate_sphere(self, n_idx):

        # Define the z-array
        z = np.linspace(-self.radius, 0, num = n_idx)
        # Calculate r for sphere
        r = np.sqrt(self.radius**2 - z**2)

        # Identify index for the dome opening
        idx_r0_l = np.argmin(np.absolute(r-self.r0))
        z = z[idx_r0_l:]
        r = r[idx_r0_l:]

        return z, r
    
    def _import_geometry(self):

        geometry = pd.read_csv(self.path, sep = ';')

        geometry = geometry.replace(',', '.', regex=True)

        z = geometry.iloc[:, 0].to_numpy()
        r = geometry.iloc[:, 1].to_numpy()

        z = np.asarray(z, dtype=float)
        r = np.asarray(r, dtype=float)

        return z,r

    def _compound_winding_angle(self, phi_wound,t_wound):
        
        phi_wound = np.column_stack(phi_wound)
        t_wound = np.column_stack(t_wound)
        
        idx_max = len(phi_wound[:,0])
        n_layer = len(phi_wound[0,:])
        
        t_total = np.zeros(idx_max)
        sum_term = np.zeros((idx_max,n_layer))
        
        sin_phi_wound = np.sin(phi_wound)
        t_total = np.real(np.sum(t_wound, axis=1))
        
        sum_term = t_wound / t_total[:, np.newaxis] * sin_phi_wound ** 2

        F_ratio_schuer = np.sum(sum_term, axis=1)
        
        phi_compound = np.arcsin(np.sqrt(F_ratio_schuer))

        gamma_compound = np.arcsin(np.sqrt(np.sum(t_wound * np.sin(phi_wound)**2) / np.sum(t_wound)))
        
        return phi_compound
    

    def _winding_thickness(self, r, j):

        if self.hoop_layer[j] == True:
            t_wound = 2 * self.manufacturing.t_T
        else:

            # Wang, R., Jiao, W., Liu, W., & Yang, F. (2011). Dome Thickness Prediction of Composite Pressure Vessels by a Cubic Spline Function and Finite Element Analysis. Polymers and Polymer Composites, 19(2-3), 227–234. https://doi.org/10.1177/0967391111019002-327    
            
            R2b = self.r0[j] + 2 * self.manufacturing.b_T
            r_b = self.r0[j] + self.manufacturing.b_T
            
            # Zhang, Qian; Xu, Hui; Jia, Xiaolong; Zu, Lei; Cheng, Shuo; Wang, Huabi (2020): Design of a 70 MPa type IV hydrogen storage vessel using accurate modeling techniques for dome thickness prediction. In Composite Structures 236, p. 111915. DOI: 10.1016/j.compstruct.2020.111915.

            n_R = 1
            
            # Lin, Jiao; Zheng, Chuanxiang; Dai, Yuchen; Wang, Zhenyu; Lu, Jinjie (2023): Prediction of composite pressure vessel dome contour and strength analysis based on a new fiber thickness calculation method. In Composite Structures 306, p. 116590. DOI: 10.1016/j.compstruct.2022.116590.
            m0 = self.m_R[j]
            
            def fun1(r):
                return 2 * pi * r * self.m_R[j] * n_R / pi * np.arccos(self.r0[j]/r) * self.manufacturing.t_T

            def fun2(r):
                return 2 * pi * r * self.m_R[j] * n_R / pi * (np.arccos(self.r0[j]/R2b) - np.arccos(r_b/R2b)) * self.manufacturing.t_T
            
            int1 = integrate.quad(fun1,self.r0[j],r_b)
            int2 = integrate.quad(fun2,r_b,R2b)

            V_const = int1[0] + int2[0]
            
            ### Gleichungssystem 22
            A11 = 1;
            A12 = self.r0[j];
            A13 = self.r0[j]**2;
            A14 = self.r0[j]**3;
            A21 = 1;
            A22 = R2b;
            A23 = R2b**2;
            A24 = R2b**3;
            A31 = 0;
            A32 = 1;
            A33 = 2*R2b;
            A34 = 3*R2b**2;
            A41 = pi*(R2b**2-self.r0[j]**2);
            A42 = 2*pi/3*(R2b**3-self.r0[j]**3);
            A43 = pi/2*(R2b**4-self.r0[j]**4);
            A44 = 2*pi/5*(R2b**5-self.r0[j]**5);
            
            Matrix_A = np.array([[A11, A12, A13, A14],[A21, A22, A23, A24],[A31, A32, A33, A34],[A41, A42, A43, A44]])
            
            b1 = 2 * self.manufacturing.t_T * pi * self.R_i_guess[j] * np.cos(self.phi_R_guess[j]) / (m0 * self.manufacturing.b_T);
            b2 = self.m_R[j] * n_R/pi * (np.arccos(self.r0[j]/R2b)-np.arccos((r_b)/R2b))*self.manufacturing.t_T;
            b3 = self.m_R[j] * n_R/pi * (self.r0[j]/(R2b*np.sqrt(R2b**2-self.r0[j]**2))-r_b/(R2b*np.sqrt(R2b**2-r_b**2)))*self.manufacturing.t_T;
            b4 = V_const;
            
            Matrix_b = np.array([b1, b2, b3, b4])
            
            Matrix_ABCD = np.linalg.inv(Matrix_A).dot(Matrix_b)
                
            A = Matrix_ABCD[0]
            B = Matrix_ABCD[1]
            C = Matrix_ABCD[2]
            D = Matrix_ABCD[3]

            if r < R2b:
                t_wound = A+B*r+C*r**2+D*r**3
            else:
                t_wound = self.m_R[j] * n_R/pi*(np.arccos(self.r0[j]/r)-np.arccos((self.r0[j] + self.manufacturing.b_T)/r))*self.manufacturing.t_T
        
        return t_wound


    def _m_R_optimisation(self,j):

        # Set the m_R value to the previous layer to start the optimisation
        # or keep it in case the optimisation is turned off
        self.m_R[j] = self.m_R[j-1] / self.multi_layer[j-1]

        if self.optimisation.m_R_optimisation == False:
            optimise_m_R = False
        else:
            optimise_m_R = True
            
        while optimise_m_R == True:
                        
            t_wound_R = self._winding_thickness(self.R_i_guess[j], j)
            
            if abs(t_wound_R - self.multi_layer[j] * 2 * self.manufacturing.t_T) < 0.01:
                optimise_m_R = False
                # print('m_R_optimisation finished: Deviation of thickness < 0.01')

            elif t_wound_R - self.multi_layer[j] * 2 * self.manufacturing.t_T > 0:
                self.m_R[j] = self.m_R[j] - 1

                # print('m_R reduction')
                
                try:
                    if m_R_increase == True:
                        optimise_m_R = False
                except:
                    pass
                m_R_increase = False
                
            else:
                self.m_R[j] = self.m_R[j] + 1

                # print('m_R increase')

                try:
                    if m_R_increase == False:
                        optimise_m_R = False
                except:
                    pass
                m_R_increase = True


    def _winding_angle(self,j,i,k):

        arcsin_term = (self.r[j-1,i-1]*np.sin(self.phi_wound[j,i-1]))/(self.r[j-1,i] * (1 - self.r[j-1,i-1] * np.sin(self.phi_wound[j,i-1]) * self.lamb[j,k] * (self.z[j-1,i]-self.z[j-1,i-1])/(self.r[j-1,i]*self.r[j-1,i-1])))

        # logger.info(f'arcsin_term = {arcsin_term}')

        if arcsin_term > 1 or arcsin_term < 0:
            self.phi_wound[j,i] = -1
            self.slippage_too_high = j
            logger.debug(f'Layer {j}; idx {i}; section {k}: No winding angle computable. arcsin_term={arcsin_term}')

            logger.debug(f'r[j-1={j-1},i={i-1}] = {self.r[j-1,i-1]}, r[j-1={j-1},i={i}] = {self.r[j-1,i]}')
            logger.debug(f'z[j-1={j-1},i={i-1}] = {self.z[j-1,i-1]}, z[j-1={j-1},i={i}] = {self.z[j-1,i]}')
            logger.debug(f'phi_wound[j={j},i-1={i-1}] = {self.phi_wound[j,i-1]}')
            logger.debug(f'lamb[j={j},k={k}] = {self.lamb[j,k]}')

        else:
            self.phi_wound[j,i] = np.arcsin(arcsin_term)

    def _layer_adjustment(self, i, j, k, layer_optimisation_coordinate, last_section_value):

        multi_layer_adjustment = False
        layer_adjustment_value = False

        ### t_diff always includes the value from i-1, this is important for layer_adjustment()
        t_diff = self.t_wound_total[i-1:i+1] - self.t_iso[i-1:i+1]
        t_strich = np.gradient(self.t_wound_total[i-1:i+1],self.z[0,i-1:i+1])

        if self.hoop_layer[j] == True:
            epsilon_phi = self.optimisation.epsilon_phi_hoop
        else:
            epsilon_phi = self.optimisation.epsilon_phi_helical

        if t_strich[1] < 0 and np.all(t_diff[:] < 0) and self.multi_layer[j] < 2:
            
            self.multi_layer[j] += 1
            multi_layer_adjustment = True

            logger.info(f'optimisation: layer {j} thickness increase by factor {self.multi_layer[j]}')

        elif self.n_layer[i-1] == self.n_layer[i]:

            if t_diff[1] < 0 and t_strich[1] < 0:

                self.n_layer[i:] = int(self.n_layer[i] + 1)

                logger.debug(f'variation: {self.variation_name}: optimisation: additional layer {self.n_layer[i]} for iso thickness at z[0,{i}]={self.z[0,i]}')

                layer_adjustment_value = True
            
            elif t_strich[1] < 0 and self.phi_compound[i] < (self.phi_iso[i] - epsilon_phi/180*pi) and self.t_wound_total[i] <= (self.optimisation.delta_h * self.t_iso[i]) and layer_optimisation_coordinate == True:
                
                self.n_layer[i:] = int(self.n_layer[i] + 1)

                logger.debug(f'optimisation: additional layer {self.n_layer[i]} for iso angle at z[0,{i}]={self.z[0,i]}')

                layer_adjustment_value = True

        return layer_adjustment_value, multi_layer_adjustment

    def _isotensoid_laminate(self):
        """Calculate isotensoid laminate properties based on vessel geometry and material model."""
        # Calculate geometry derivatives
        r_strich = np.gradient(self.r_i_cfrp, self.z_i_cfrp)
        R2strich = np.gradient(r_strich, self.z_i_cfrp)
        
        lambda_r = np.sqrt(1 + r_strich**2)
        
        # Principal curvature radii
        R1 = -lambda_r**3 / R2strich
        R2 = self.r_i_cfrp * lambda_r

        # For orthotropic material model
        # Using z as decreasing function (as in Vasiliev)
        r_i_cfrp = self.r_i_cfrp
        r_i_liner = self.r_i_liner
        
        r_B = self.r_B
        r0 = r_i_cfrp[0]

        r_B_index = np.argmin(np.abs(r_i_cfrp - r_B))
        
        # Initialize arrays
        self.t_iso = np.empty_like(r_i_cfrp)
        self.phi_iso = np.empty_like(r_i_cfrp)
        p = np.empty_like(r_i_cfrp)
        T = np.empty_like(r_i_cfrp)
        
        # Material properties
        E1 = self.composite.E11
        if self.material_model == 'orthotropic':
            E2 = self.composite.E22
        elif self.material_model == 'monotropic':
            E2 = 0
        elif self.material_model == 'degraded':
            E1 = 132699.8
            E2 = 3600
        else:
            logger.error(f'Unknown material model: {self.material_model}')
            sys.exit()

        R11t = self.composite.R11t
        niu12 = self.composite.niu12
        niu21 = E2 / E1 * niu12
        
        # Normalized stiffness parameters (Vasiliev eq. 6.7)
        E1 = E1 / (1 + niu21)
        E2 = E2 / (1 + niu12)
        
        # Stiffness ratio (Vasiliev eq. 6.93)
        s = E2 / E1
        t = 1 - s
        
        # Calculate pressure distribution
        p[r_B_index:] = self.p_nwp * self.S
        p[:r_B_index] = self.p_nwp * self.S * r_B**2 / (r_B**2 - r0**2)
        
        # Calculate tension force
        T[r_B_index:] = p[r_B_index:] * r_i_liner[r_B_index:]**2 / 2
        T[:r_B_index] = p[:r_B_index] * (r_i_liner[:r_B_index]**2 - r0**2) / 2
        
        # Calculate membrane forces
        N_alpha = R2 * T / (r_i_liner**2)
        N_beta = p * R2 * (1 - (R2*T) / (R1*p*r_i_liner**2))
        
        # Calculate stress ratio
        omega = N_beta / N_alpha
        
        # Calculate optimal winding angle (Vasiliev eq. 6.92)
        sqrt_arg = (1 - omega * s) / (omega * t + t)
        sqrt_arg = np.maximum(sqrt_arg, 0)  # Ensure non-negative values

        logger.debug(f'N_alpha = {N_alpha[-20:-1]}')
        logger.debug(f'N_beta = {N_beta[-20:-1]}')
        logger.debug(f'omega = {omega[-20:-1]}')
        logger.debug(f's = {s}')
        logger.debug(f't = {t}')

        self.phi_iso = np.arccos(np.sqrt(sqrt_arg))
        
        # Calculate isotensoid thickness (Vasiliev eq. 6.94)
        self.t_iso = R2 * T * E1 / (r_i_liner**2 * R11t * (E1 * np.cos(self.phi_iso)**2 + E2 * np.sin(self.phi_iso)**2))
        
        # Fix numerical instability at dome
        self.phi_iso[0] = self.phi_iso[2]
        self.phi_iso[1] = self.phi_iso[2]

        # Calculate membrane forces for analysis
        self.N_long = N_alpha
        self.N_circ = N_beta
        
        # Calculate outer contour based on thickness
        self.z_o_iso, self.r_o_iso = self._outer_contour_array(self.z_i_cfrp, self.r_i_cfrp, self.t_iso)

    def _outer_contour_array(self, z, r, t_wound, z_grad = None, r_grad = None):

        # Currently the outer contour is perpendicular to z_grad, r_grad
        # this can be set to the inner surface for equivalent behaviour to _outer_contour()
        if z_grad is None or r_grad is None:
            z_grad = z
            r_grad = r

        r_strich = np.gradient(r_grad,z_grad)
        
        # Steigungswinkel
        alpha = np.arctan(r_strich)
        
        z_o = z - t_wound * np.sin(alpha)
        r_o = r + t_wound * np.cos(alpha)
        
        return z_o, r_o


    def _outer_contour(self,j,i):

        # Currently the outer contour is perpendicular to the inner surface
        r_strich = np.gradient(self.r[0,i-1:i+1], self.z[0,i-1:i+1])

        # Steigungswinkel
        alpha = np.arctan(r_strich[0])
        
        self.z[j,i] = self.z[j-1,i] - self.t_wound[j,i] * np.sin(alpha)
        self.r[j,i] = self.r[j-1,i] + self.t_wound[j,i] * np.cos(alpha)

    
    def _lamb_optimisation(self,idx_sections,k,j_max,i,lamb_change,multi_layer_adjustment):

        # Disables additional layers to incease compound angle as long as lambda optimisation is still running
        # In case of maximum friction reached or slippage is too high in layers a optimisation of the section allowing the
        # layer optimisation is enabled (layer_optimisation_ongoing is set True in these cases below)
        # layer_optimisation_ongoing = False

        lamb_ref_set = False

        # !!!! Coming from lambda with slippage - first the slipping layers are adjusted before the slippage in all layers is evenly reduced
        # therefore, at the moment a start at lamb = 0 ist necessary at reduced performance
        error_compound_section = np.mean(self.phi_compound[idx_sections[k]:i] - self.phi_iso[idx_sections[k]:i])

        # Any layer with slippage below the friction maxmium - Tolerance of 1e-8 is added to prevent numerical errors
        below_friction = (abs(self.lamb[1:j_max,k]) + abs(self.optimisation.delta_lamb)) <= self.manufacturing.mu
        
        any_below_friction = np.any(below_friction)
       
        # Any layer with slippage below the too high lambda - not necessary as usually not all layers slip due to high lambda - Tolerance of 1e-8 is added to prevent numerical errors
        no_slippage = (abs(self.lamb[1:j_max,k]) + abs(self.optimisation.delta_lamb)) < self.lamb_slippage_too_high[1:j_max,k]
        any_no_slippage = np.any(no_slippage)

        no_slippage_and_below_friction = below_friction & no_slippage
        any_no_slippage_and_below_friction = np.any(no_slippage_and_below_friction)


        if multi_layer_adjustment:
            lamb_optimisation_ongoing = True
            self.lamb[:,k] = 0.0

        # Optimisation: Slippage in one of the layers is too high
        elif self.slippage_too_high != 0:

            # lamb_optimisation_ongoing == True means the section is calculated again with the new lamb
            # This needs to be done in any case as the section was aborted due to slippage too high
            lamb_optimisation_ongoing = True

            j = self.slippage_too_high

            geometric_factor = (self.z[j-1,i] - self.z[j-1,i-1]) / (self.r[j-1,i-1] * self.r[j-1,i])

            if geometric_factor > 0:
                self.lamb[j,k] = self.lamb[j,k] - self.optimisation.delta_lamb
            else:
                self.lamb[j,k] = self.lamb[j,k] + self.optimisation.delta_lamb
                            
        # Stop optimisation: Compound and iso angle are close enough
        elif abs(error_compound_section) <= self.optimisation.epsilon_MSD:
            logger.info(f'variation: {self.variation_name}: optimisation: below error threshold')
            ### If the compound error of the section is below the error threshold the optimisation is stopped
            lamb_optimisation_ongoing = False
            # Only if layer optimisation cycle is wanted after the MSD is below the threshold
            # layer_optimisation_ongoing = True

        # self.lamb_slippage_too_high is set to mu + delta_lamb or the slippage value for the respective layer
        elif error_compound_section < -self.optimisation.epsilon_MSD and any_no_slippage_and_below_friction:
            if lamb_change == 'decreased':
                logger.info('variation: {self.variation_name}: optimisation: aborted to prevent diverging lamb value')
                lamb_optimisation_ongoing = False
            else:
                logger.debug(f'variation: {self.variation_name}: optimisation: lambda increase to {self.lamb[1,k] + self.optimisation.delta_lamb:.3f}')

            # j_max is the j value of the last current layer - as the last value in the loop is excluded this must be j_max + 1
            for j in range(1,j_max + 1):
                if abs(self.lamb[j,k] + self.optimisation.delta_lamb) <= self.manufacturing.mu and (self.lamb[j,k] + self.optimisation.delta_lamb) < self.lamb_slippage_too_high[j,k]:
                    self.lamb[j,k] = self.lamb[j,k] + self.optimisation.delta_lamb
                    # Set a reference lambda value for the layers with no slippage - this is used in the next section as starting value
                    if lamb_ref_set == False:
                        self.lamb_ref[k] = self.lamb[j,k]
                        lamb_ref_set = True
                else:
                    logger.info(f'variation: {self.variation_name}: No slippage adjustment in layer {j}, lamb = {self.lamb[j,k]:.3f}')

            lamb_change = 'increased'
            lamb_optimisation_ongoing = True
        # Optimisation to minimise deviation of compound and iso angle

        elif error_compound_section > self.optimisation.epsilon_MSD and any_no_slippage_and_below_friction:
            
            if lamb_change == 'increased':
                lamb_optimisation_ongoing = False
                logger.info('optimisation: aborted to prevent diverging lamb value')
            else:
                logger.debug(f'optimisation: lambda decrease to {self.lamb[1,k] - self.optimisation.delta_lamb:.3f}')
            for j in range(1,j_max):
                if abs(self.lamb[j,k] - self.optimisation.delta_lamb) <= self.manufacturing.mu and abs(self.lamb[j,k] - self.optimisation.delta_lamb) < self.lamb_slippage_too_high[j,k]:
                    self.lamb[j,k] = self.lamb[j,k] - self.optimisation.delta_lamb
                    # Set a reference lambda value for the layers with no slippage - this is used in the next section as starting value
                    if lamb_ref_set == False:
                        self.lamb_ref[k] = self.lamb[j,k]
                        lamb_ref_set = True
                else:
                    logger.info('No slippage adjustment in layer ' + str(j))
                    logger.info(f'self.lamb_slippage_too_high[{j},{k}] ' + str(self.lamb_slippage_too_high[j,k]))
                    logger.info(f'self.lamb[{j},{k}] ' + str(self.lamb[j,k]))
            lamb_change = 'decreased'

            lamb_optimisation_ongoing = True
        else:
            if any_below_friction == False:
                logger.info('no optimisation: slippage is set to maximum friction')
                # self._debug_plot(i,k)
            elif any_no_slippage == False:
                logger.info('no optimisation: all plys reached their maximum slippage')
            else:
                logger.info('no optimisation: all plys reached their maximum slippage or are set to maximum friction')
                logger.info(f'error_compound_section = {error_compound_section}')
                logger.info(f'below_friction = {below_friction}')
                logger.info(f'no_slippage = {no_slippage}')
                # Detailed per-layer status
                for j_debug in range(len(below_friction)):
                    logger.info(f"Layer {j_debug+1}: below_friction={below_friction[j_debug]}, no_slippage={no_slippage[j_debug]}")


            lamb_optimisation_ongoing = False
            # Only if layer optimisation cycle is wanted after the MSD is below the threshold
            # layer_optimisation_ongoing = True

            # Compound angle deviation is not below the error threshold, but no further slippage optimisation is possible
            # therefore layer_optimisation_ongoing is set True, to start the optimisation of the compound angle in the section
            # by adding additional layers (an addional layers can only increase phi_compound, only for error_compound_section < 0)
            # if error_compound_section < 0:
            #     layer_optimisation_ongoing = True

        return lamb_optimisation_ongoing,lamb_change
    
    def _debug_plot_not_finished(self,i,j,k):
        import matplotlib.pyplot as plt
        # Debug plot for layup
        plt.figure(figsize=(10, 6))
        plt.plot(self.z_o_iso[:i],self.r_o_iso[:i],color='red',linewidth=1)
        for j in range(0,20):
            plt.plot(self.z[j,:i],self.r[j,:i],color='black',linewidth=1)
        plt.savefig(f'debug_layup_{i:04d}_layer{j:02d}_lamb_{self.lamb[1,k]}.png', dpi=300)
        plt.close()
        
        # Debug plot for angle
        plt.figure(figsize=(10, 6))
        plt.plot(self.z[0,:i],self.phi_iso[:i],color='red',linewidth=1)
        for j in range(0,20):
            plt.plot(self.z[0,:i],self.phi_wound[j,:i],color='black',linewidth=1)
        plt.savefig(f'debug_angle_{i:04d}_layer{j:02d}_lamb_{self.lamb[1,k]}.png', dpi=300)
        plt.close()
        
        # Debug plot for thickness
        plt.figure(figsize=(10, 6))
        plt.plot(self.z[0,:i],self.t_iso[:i],color='red',linewidth=1)
        for j in range(0,20):
            plt.plot(self.z[0,:i],self.t_wound[j,:i],color='black',linewidth=1)
        plt.savefig(f'debug_thickness_{i:04d}_layer{j:02d}_lamb_{self.lamb[1,k]}.png', dpi=300)
        plt.close()

    def _debug_plot(self,i,k):
        import matplotlib.pyplot as plt
        # Debug plot for layup
        plt.figure(figsize=(10, 6))
        plt.plot(self.z_o_iso[:i],self.r_o_iso[:i],color='red',linewidth=1)
        for j in range(0,10):
            plt.plot(self.z[j,:i],self.r[j,:i],color='black',linewidth=1)
        plt.savefig(f'debug_layup_{i:04d}_lamb_{self.lamb[1,k]}.png', dpi=300)
        plt.close()
        
        # Debug plot for angle
        plt.figure(figsize=(10, 6))
        plt.plot(self.z[0,:i],self.phi_iso[:i],color='red',linewidth=1)
        plt.plot(self.z[0,:i],self.phi_compound[:i],color='blue',linewidth=1)
        for j in range(0,10):
            plt.plot(self.z[0,:i],self.phi_wound[j,:i],color='black',linewidth=1)
        plt.savefig(f'debug_angle_{i:04d}_lamb_{self.lamb[1,k]}.png', dpi=300)
        plt.close()
        
        # Debug plot for thickness
        plt.figure(figsize=(10, 6))
        plt.plot(self.z[0,:i],self.t_iso[:i],color='red',linewidth=1)
        for j in range(0,10):
            plt.plot(self.z[0,:i],self.t_wound[j,:i],color='black',linewidth=1)
            plt.plot(self.z[0,:i],self.t_wound_total[:i],color='blue',linewidth=1)
        plt.savefig(f'debug_thickness_{i:04d}_lamb_{self.lamb[1,k]}.png', dpi=300)
        plt.close()

    def _intersection(self,x1,x2,x3,x4,y1,y2,y3,y4):
        d = (x1-x2)*(y3-y4) - (y1-y2)*(x3-x4)
        ## Determinant of the coefficient matrix of the system of equations representing the two lines. If d is zero, it means the lines are parallel and there’s no intersection
        if d:
            xs = ((x1*y2-y1*x2)*(x3-x4) - (x1-x2)*(x3*y4-y3*x4)) / d
            ys = ((x1*y2-y1*x2)*(y3-y4) - (y1-y2)*(x3*y4-y3*x4)) / d
            ## Check if the intersection point lies within both line segments
            if (xs >= min(x1,x2) and xs <= max(x1,x2) and
                xs >= min(x3,x4) and xs <= max(x3,x4)):
                
                return xs, ys

    def _intersection_discrete_curve(self,x,y):
        idx_intersection_left = np.empty([0,0])
        idx_intersection_right = np.empty([0,0])
        idx_del = np.array([]).astype(dtype = int)
        
        Intersection = False
        
        xs, ys = [], []
        for i in range(len(x)-1):
            for j in range(i-1):
                ## In case of intersection xs_ys =! 0
                if xs_ys := self._intersection(x[i],x[i+1],x[j],x[j+1],y[i],y[i+1],y[j],y[j+1]):
                    xs.append(xs_ys[0])
                    ys.append(xs_ys[1])
                    Intersection = True
                    ## In case of intersection xs =! 0
                    if xs:
                        Intersection = True
                        idx_intersection_left = np.append(idx_intersection_left,i)
                        idx_intersection_right = np.append(idx_intersection_right,j+1)

                        logger.debug(idx_intersection_left,idx_intersection_right)
        
        
        for i in range(len(idx_intersection_left + 1)):
            idx_start = min(idx_intersection_left[i],idx_intersection_right[i]).astype(int)
            idx_stop = max(idx_intersection_left[i],idx_intersection_right[i]).astype(int)
            
        
        if Intersection == True:
            idx_del = np.arange(idx_start,idx_stop + 1)
        else:
            idx_del = 0
            idx_start = 0
            idx_stop = 0
            xs = 0
            ys = 0

        # start-1 and stop+1 to return the values for line interpolation (not first and last value of deleted curve part)
        return Intersection, idx_del, idx_start, idx_stop, xs, ys, x[idx_start-1], x[idx_stop+1], y[idx_start-1], y[idx_stop+1]

    def _interpolate_points(self,idx_del,x1,x2,y1,y2):
    
        n_idx = len(idx_del)
        # Create an array of indices
        indices = np.linspace(0, 1, n_idx)
        
        # Calculate the interpolated x and y coordinates
        x_interpol = x1 + indices * (x2 - x1)
        y_interpol = y1 + indices * (y2 - y1)
        
        return x_interpol, y_interpol
    
    def _new_curve(self,z_o,r_o):

        Intersection, idx_del, idx_start, idx_stop, z_s, r_s, z_start, z_stop, r_start, r_stop = self._intersection_discrete_curve(z_o,r_o)

        if Intersection:

            logger.info('Intersection found')

            z_interpol, r_interpol = self._interpolate_points(idx_del, z_start, z_stop, r_start, r_stop)
            z_o_new = z_o
            r_o_new = r_o
            z_o_new[idx_start:idx_stop+1] = z_interpol
            r_o_new[idx_start:idx_stop+1] = r_interpol

            return z_o_new, r_o_new

        else:
            return z_o, r_o

    def layup_layerwise(self):

        idx_max = len(self.z_i_cfrp) - 1
        idx_R = np.argmax(self.r_i_cfrp)
        R = self.r_i_cfrp[idx_R]
        idx_r0_calc = np.zeros(self.n_layer_max + 1,dtype = int)

        for j in range(1,self.n_layer_max + 1):

            idx_r0_calc[j] = np.argmin(np.abs(self.r0[j] - np.nan_to_num(self.r[j-1], nan=0)))

            for i in range(idx_r0_calc[j] + 1,idx_max):

                self._winding_angle(j,i,0)
                self.t_wound[j,i] = self._winding_thickness(self.r[j-1,i],j)
                self._outer_contour(j,i)

            self.z[j,idx_r0_calc[j]:-1],self.r[j,idx_r0_calc[j]:-1] = self._new_curve(self.z[j,idx_r0_calc[j]:-1],self.r[j,idx_r0_calc[j]:-1])

        for i in range(0,idx_max):
            self.t_wound_total[i] = np.sum(self.t_wound[:,i])
            self.phi_compound[i] = self._compound_winding_angle(self.phi_wound[:,i],self.t_wound[:,i])

    def hoop_layers(self):

        phi_hoop = 89 / 180 * pi
        phi_wound_cylinder = self.phi_wound[1:self.n_layer_max,-1]
        t_wound_cylinder = self.t_wound[1:self.n_layer_max,-1]
        phi_compound_cylinder = self._compound_winding_angle(phi_wound_cylinder,t_wound_cylinder)
        self.n_hoop_layer = 0

        while phi_compound_cylinder < (54.7 / 180 * pi):

            self.n_hoop_layer += 1

            t_wound_cylinder = np.append(t_wound_cylinder, 2 * self.manufacturing.t_T)
            phi_wound_cylinder = np.append(phi_wound_cylinder,phi_hoop)
            phi_compound_cylinder = self._compound_winding_angle(phi_wound_cylinder,t_wound_cylinder)

        self.t_hoop_layers = self.n_hoop_layer * 2 * self.manufacturing.t_T

        logger.debug(f'phi_compound_cylinder = {phi_compound_cylinder/pi*180}')

        return self.n_hoop_layer, self.t_hoop_layers

    def calculate(self, composite_virgin):

        self.composite = composite_virgin

        logger.debug(f'Vessel: calculate() Input strength - R11t: {self.composite.R11t:.2f}')

        self._isotensoid_laminate()

        if self.wound_layup == 1:
            self._winding_layup()

        self._interpolate_values()

        # self._get_analysis_layups()

        logger_ref.debug(f"Vessel: calculate() end: self.analysis_layups.shape = {self.analysis_layups.shape}; id = {id(self.analysis_layups)}")


    def _winding_layup(self):
        #------------------------------------------------------------------------
        # Definition of indeces and initialisation of arrays
        #------------------------------------------------------------------------
        # Relevant indeces of tank along z-axis
        # len returns the length, but the indexes start at 0, therefore len(z_i_cfrp) - 1
        idx_max = len(self.z_i_cfrp) - 1
        idx_R = np.argmax(self.r_i_cfrp)
        R = self.r_i_cfrp[idx_R]

        # # Log input variables before calculating t_max and n_layer_max_in
        # logger.info(f"Calculating t_max: p_nwp={self.p_nwp}, S={self.S}, R={R}, sigma1={self.composite.R11t}")
        # logger.info(f"Constants for n_layer_max_in calculation: manufacturing.t_T={self.manufacturing.t_T}")

        # Maximum thickness of the laminate (at R)
        t_max = 3/2 * self.p_nwp * self.S * R / self.composite.R11t
        # Maximum number of wound layers at R (additional layer to allow advanced optimisation)
        n_layer_max_in = np.ceil(t_max / (2 * self.manufacturing.t_T)).astype(int) * 2

        logger.debug(f"t_max = {t_max:.2f}, n_layer_max_in = {n_layer_max_in}, p_nwp = {self.p_nwp}, S = {self.S}, R = {R}, sigma1 = {self.composite.R11t}")

        # Array from 0 to n_layer_max_in
        j_layer = np.arange(0,n_layer_max_in + 1)
        # Calculate the predicted maximum inner radius of each layer
        self.R_i_guess = R + (j_layer-1) * (2 * self.manufacturing.t_T)
        # n_layer_max + 1 because layer 0 is the core
        self.r0 = np.zeros(n_layer_max_in + 1)
        self.multi_layer = np.ones(n_layer_max_in + 1, dtype=int)
        # idx_max is the max index, therefore the length must be idx_max + 1, as the arrays start at 0
        self.z = np.full((n_layer_max_in + 1,idx_max + 1), np.nan)
        self.r = np.full((n_layer_max_in + 1,idx_max + 1), np.nan)
        # self.phi_wound = np.full((n_layer_max_in + 1,idx_max + 1), np.nan)
        # self.t_wound = np.full((n_layer_max_in + 1,idx_max + 1), np.nan)
        # self.phi_compound = np.full(idx_max + 1, np.nan)
        # self.t_wound_total = np.full(idx_max + 1, np.nan)

        # self.z = np.zeros((n_layer_max_in + 1,idx_max + 1))
        # self.r = np.zeros((n_layer_max_in + 1,idx_max + 1))

        self.phi_wound = np.zeros((n_layer_max_in + 1,idx_max + 1))
        self.t_wound = np.zeros((n_layer_max_in + 1,idx_max + 1))
        self.phi_compound = np.zeros(idx_max + 1)
        self.t_wound_total = np.zeros(idx_max + 1)

        self.m_R = np.ones(n_layer_max_in + 1) * 200
        # Define opening of core and of first layer as the first radius in the given geometry
        self.r0[0] = self.r_i_cfrp[0]
        self.r0[1] = self.r_i_cfrp[0]
        self.phi_compound[0] = pi/2
        self.z[0,:] = self.z_i_cfrp
        self.r[0,:] = self.r_i_cfrp
        # Define values for the first index of the first layer
        self.z[1,0] = self.z[0,0]
        self.r[1,0] = self.r[0,0]
        self.t_wound[1,0] = self.manufacturing.t_T / 8
        self.phi_wound[1,0] = pi/2

        if hasattr(self.optimisation, 'n_sec'):
            n_sec = self.optimisation.n_sec
            dsec = abs(self.z[0,-1] - self.z[0,0]) / n_sec
        else:
            n_sec = int(np.ceil(abs(self.z[0,-1]-self.z[0,0]) / self.optimisation.dsec))
            dsec = self.optimisation.dsec

        # n_sec + 1 because lamb[0] is needed for first reference
        # Could be set to self.lamb = np.ones((n_layer_max_in + 1,n_sec + 1)) * self.manufacturing.mu - may caue issues for lamb_optimisation
        self.lamb = np.zeros((n_layer_max_in + 1,n_sec))
        self.lamb_ref = np.zeros(n_sec)
        #self.lamb = np.ones((n_layer_max_in + 1,n_sec)) * self.manufacturing.mu

        self.phi_R_guess = np.zeros(n_layer_max_in + 1)
        self.lamb_plot = np.zeros((n_layer_max_in + 1,idx_max + 1))
        self.lamb_slippage_too_high = np.ones((n_layer_max_in + 1,n_sec)) * (self.manufacturing.mu + (self.optimisation.delta_lamb / 2))
        self.n_layer = np.ones(idx_max + 1, dtype=int)
        addend = np.zeros((n_layer_max_in + 1,idx_max + 1))
        sum_term = np.zeros((n_layer_max_in + 1,idx_max + 1))

        # First section starts with 1 to allow all calculations needing i-1
        idx_sections = [1]
        last_section_value = False
        self.slippage_too_high = int(0)
        lamb_optimisation_ongoing = True
        layer_optimisation_ongoing = False
        layer_optimisation_executed = False
        self.hoop_layer = np.full(n_layer_max_in + 1, False)

        k = 0
        i = 0
        lamb_change = 'initial'

        #------------------------------------------------------------------------
        # Loop through all coordinates
        #------------------------------------------------------------------------
        # i gets incremented by 1 directly and i + 1 is needed in the calculation (therefore < idx_max - 1)
        while i < idx_max:
            # Incrementing i to start with 1, to allow return of i-1 values
            i = i + 1

            #print(f'i={i}')

            if last_section_value:

                if lamb_optimisation_ongoing or (layer_optimisation_ongoing and not layer_optimisation_executed):

                    # Setting t_wound and phi_wound of all layers from the beginning of the section [self.n_layer[i+1] that is being optimised
                    # with the new values from self._lamb_optimisation(idx_sections,k,i) and from the longitudinal coordinate ,i+1:]
                    self.t_wound[self.n_layer[i]:, i:] = 0
                    self.phi_wound[self.n_layer[i]:, i:] = 0
                    self.z[self.n_layer[i]:, i:] = 0
                    self.r[self.n_layer[i]:, i:] = 0
                    sum_term[self.n_layer[i]:, i:] = 0
                    addend[self.n_layer[i]:, i:] = 0
                    self.n_layer[i:] = self.n_layer[i-1]
                    last_section_value = False

                else:
                    ###### Logging
                    if np.all(self.lamb[:self.n_layer[i-1]+1, k] == self.lamb[1, k]):
                        logger.info(f'Section {k} ends with lambda = {self.lamb[1, k]:.3f}')
                    else:
                        # Find the lambda value that most layers have
                        unique, counts = np.unique(self.lamb[:self.n_layer[i-1]+1, k], return_counts=True)
                        most_common_lambda = unique[np.argmax(counts)]
                        logger.info(f'Section {k} ends with most common lambda = {most_common_lambda:.3f}')
                        logger.info('Differing lambdas:')
                        for j in range(1, self.n_layer[i-1]+1):
                            if self.lamb[j, k] != most_common_lambda:
                                logger.info(f'Layer {j}: lambda = {self.lamb[j, k]:.3f}')
                    logger.info(f'Section {k} ends with {self.n_layer[i]} layers')
                    ##########
                    k = k + 1
                    lamb_optimisation_ongoing = True
                    layer_optimisation_ongoing = False
                    layer_optimisation_executed = False
                    logger.info('------------------------------------------------------------------------')
                    logger.info(f'Section {k} starting at z[0,{i}] = {self.z[0,i]}')
                    logger.info('------------------------------------------------------------------------')

                    idx_sections.append(i)
                    last_section_value = False

                    lamb_change = 'initial'

            # Resetting optimisation parameters
            layer_adjustment_value = False
            self.slippage_too_high = int(0)

            #------------------------------------------------------------------------
            # Check if this is the last z-value in the current section
            #------------------------------------------------------------------------
            # Check if this is the last z-value in the current section
            # z[0,i+1] is larger than section boundary or i+1 is the last overall z-value
            if i == idx_max or self.z[0,i+1] > self.z[0,0] + (k+1) * dsec:
                last_section_value = True
                
            #------------------------------------------------------------------------
            # Loop through all layers
            #------------------------------------------------------------------------
            j = 0
            while j < self.n_layer[i] and self.slippage_too_high == 0:
                
                j = j + 1
                
                self.phi_R_guess[j] = np.arcsin(self.r0[j] / self.R_i_guess[j])

                #------------------------------------------------------------------------
                # Initialisation of a new layer
                #------------------------------------------------------------------------
                if layer_adjustment_value == True:
                    # if j == 3:
                    #     logger.debug(f'self.r[j={j-1},i={i}] = {self.r[j-1,i]}')
                    # -0.00001 to prevent an error in _winding_angle() due to computational inaccuracies
                    self.r0[j] = self.r[j-1,i] - 0.00001

                    # logger.debug(f'self.r0[j] = {self.r0[j]}')

                    # Calculation of the phi_R_guess of the next layer is needed here, as r0 of the next layer is only now known
                    # and it is needed for the m_R_optimisation
                    # phi_R_guess gets overwritten above with the same value in the next increment

                    # If r0 is within two-width of the bandwidth, the layer is considered a hoop layer

                    if self.r0[j] > (self.R_i_guess[j] - 2 * self.manufacturing.t_T):
                        #self.r0[j] = self.R_i_guess[j] - 0.01
                        self.hoop_layer[j] = True
                        
                    else:
                        self.phi_R_guess[j] = np.arcsin(self.r0[j] / self.R_i_guess[j])
                        self.hoop_layer[j] = False
                        self._m_R_optimisation(j)

                    self.phi_wound[j,i] = pi/2
                    self.slippage_too_high = 0

                    # if j == 3:
                    #     logger.debug(f'self.r[j={j-1},i={i}] = {self.r[j-1,i]}')

                    # In _winding_thickness it is checked for hoop or helical layer
                    # in case of helical layers the model for winding prediction is used
                    # in case of hoop layers the manufacturing thickness is set constant
                    self.t_wound[j,i] = self._winding_thickness(self.r[j-1,i],j)

                    # if j == 3:
                    #     logger.debug(f'self.r[j={j-1},i={i}] = {self.r[j-1,i]}')

                    # When lamb_slippage_too_high is set to the standard value (self.manufacturing.mu + (self.optimisation.delta_lamb / 2))
                    # then the lamb of the new layer is set to the lamb of the layer below
                    # But if in the last iteration the slippage was too high in the new layer - then lamb[j,k] keeps the already reduced value from the iteration before
                    # Do not delete - this will break the code
                    if self.lamb_slippage_too_high[j,k] == self.manufacturing.mu + (self.optimisation.delta_lamb / 2):

                        # Find the maximum value (positive or negative) of any layer in the respective section
                        # and set the slippage for the new layer to this value (keeping the sign)
                        lamb_max_idx = np.nanargmax(np.abs(self.lamb[:,k]))
                        self.lamb[j,k] = self.lamb[lamb_max_idx,k]

                        #print(f'new layer: self.lamb[j,k] = {self.lamb[j,k]}')

                    #print(f'after new layer adjustment: self.lamb = {self.lamb}')
                    #------------------------------------------------------------------------

                #------------------------------------------------------------------------
                # Evaluation of already existing layers
                #------------------------------------------------------------------------
                else:

                    # Reset value for slippage_too_high
                    self.slippage_too_high = 0

                    # _winding_angle() sets self.phi_wound[j,i] and self.slippage_too_high
                    self._winding_angle(j,i,k)

                    # If the slippage is too high, the layer number is stored directly in self.slippage_too_high
                    # and the lamb value for the slippage is stored in self.lamb_slippage_too_high[k]
                    if self.slippage_too_high != 0:
                        self.lamb_slippage_too_high[j,k] = self.lamb[j,k]
                        logger.info(f'Slippage too high in layer {j}, section {k}; lambda = {self.lamb_slippage_too_high[j,k]:.3f}')

                        logger.info(f'self.slippage_too_high = {self.slippage_too_high}')

                        # Abort the optimisation here and start again with the entire section
                        # Setting i one before the beginning of the section, as in the new loop it is incemented by 1
                        break
                    
                    # Code enhancement: move this up (phi_R_guess is needed)
                    # m_R is calculated with this formula for the first layer
                    # For subsequent layers it is calculated below via optimisation routine
                    if j == 1:
                        self.m_R[j] = 2 * pi * R / (self.manufacturing.b_T / np.cos(self.phi_R_guess[j])) * self.multi_layer[j]

                    # Predict winding thickness for the current coordinate and layer                      
                    self.t_wound[j,i] = self._winding_thickness(self.r[j-1,i],j)
                

                # Calculate the outer contour of the current layer at the current coordinate
                # self.z[j,i] and self.r[j,i] are defined by _outer_contour() using self.z[j-1,i-1:i+1],self.r[j-1,i-1:i+1],self.t_wound[j,i]
                self._outer_contour(j,i)

                #------------------------------------------------------------------------
                # All current layers at coordinate are calculated - check for new layer
                #------------------------------------------------------------------------
                if j == self.n_layer[i]:
                    # Calculate resulting compound angle and total thickness at the current coordinate
                    self.phi_compound[i] = self._compound_winding_angle(self.phi_wound[:,i],self.t_wound[:,i])
                    self.t_wound_total[i] = np.sum(self.t_wound[:,i])

                    # logger.debug(f'self.t_wound_total[i={i}] = {self.t_wound_total[i]}')

                    # In the beginning of a new section lamb_optimisation_ongoing is set True
                    # After the section optimisation using lambda is done it is set to False to allow for layer optimisation
                    if layer_optimisation_executed == False and layer_optimisation_ongoing == True:

                        # Check for maximum allowable angle deviation at the current coordinate (depending on hoop or helical layer)
                        # And set layer_optimisation_ongoing to True if the angle deviation is too high
                        if(self.phi_compound[i] + self.optimisation.epsilon_phi_helical/180*pi) < self.phi_iso[i] and self.hoop_layer[j] == False:
                            layer_optimisation_coordinate = True

                        elif(self.phi_compound[i] + self.optimisation.epsilon_phi_hoop/180*pi) < self.phi_iso[i] and self.hoop_layer[j] == True:
                            layer_optimisation_coordinate = True

                        # If angle deviation is below the threshold, the layer optimisation is not needed
                        else:
                            layer_optimisation_coordinate = False
                    
                    # If lamb optimisation is still ongoing, the layer optimisation is not yet started
                    else:
                        layer_optimisation_coordinate = False

                    layer_adjustment_value, multi_layer_adjustment = self._layer_adjustment(i,j,k,layer_optimisation_coordinate, last_section_value)

                    if last_section_value and layer_optimisation_ongoing:

                        layer_optimisation_executed = True
                        layer_optimisation_ongoing = False
                    
            # ----------------------------------------------------------
            # All layers have been calulated at the current coordinate

            self.t_wound_total[i] = np.sum(self.t_wound[:,i])
            self.phi_compound[i] = self._compound_winding_angle(self.phi_wound[:,i],self.t_wound[:,i])

            # ----------------------------------------------------------
            # In case of break due to slippage_too_high the code continues here
            # ----------------------------------------------------------
            if self.slippage_too_high != 0:
                logger.info('Break due to slippage too high')

            # Evaluation before the section is calculated again
            # For last_section_value lamb is adjusted to decrease the compound angle to iso angle deviation
            # For slippage_too_high lamb is adjusted in the respective layer to prevent slippage
            # For multi_layer_adjustment lamb is set 0 to start over with the section
            if last_section_value or self.slippage_too_high != 0 or multi_layer_adjustment:

                # New lamb values if lamb_optimisation is ongoing or the slippage is too high
                if lamb_optimisation_ongoing or self.slippage_too_high != 0:
                    if self.slippage_too_high != 0:
                        logger.info('Optimisation due to slippage too high')
                    #print(f'before _lamb_optimisation: self.lamb = {self.lamb}')
                    # In case of self.slippage_too_high != 0 lamb_optimisation_ongoing is set True
                    lamb_optimisation_ongoing, lamb_change = self._lamb_optimisation(idx_sections,k,j,i,lamb_change,multi_layer_adjustment)
                    #print(f'after _lamb_optimisation: self.lamb = {self.lamb}')

                # If lamb optimisation is done and the layer optimisation has not been executed yet
                # the layer optimisation is started
                if lamb_optimisation_ongoing == False and self.slippage_too_high == 0 and layer_optimisation_executed == False:

                    # This deletes the lamb values from layers that were added in the iteration and removed again
                    # (because the increased slippage decreased the angle deviation below the threshold)
                    self.lamb[self.n_layer[i] + 1:,k] = np.nan
                    layer_optimisation_ongoing = True

                # If lamb optimisation is ongoing or the layer optimisation has not been executed yet
                # i is set to the beginning of the section
                if lamb_optimisation_ongoing or layer_optimisation_executed == False:
                    
                    i = idx_sections[k]
                    # As the section is calculated again, last_section_value is set true
                    # even when not the last value has been reached
                    # this prompts the reset of unnecessary values (e.g. layers that have become obsolete again)
                    last_section_value = True

                    # print(f'Reset to i = {i}')

        self.lamb[0,:] = np.nan
        idx_sections.append(idx_max)
        repeat_lengths = np.zeros(n_sec, dtype=int)

        self.n_layer_max = max(self.n_layer)
        self.z_o_cfrp, self.r_o_cfrp = self._outer_contour_array(self.z_i_cfrp, self.r_i_cfrp,self.t_wound_total)

        self.phi_wound = np.where(self.phi_wound[:self.n_layer_max + 1, :] == 0, np.nan, self.phi_wound[:self.n_layer_max + 1, :])
        self.t_wound = np.where(self.t_wound[:self.n_layer_max + 1, :] == 0, np.nan, self.t_wound[:self.n_layer_max + 1, :])

        self.t_wound_total = np.where(self.t_wound_total == 0, np.nan, self.t_wound_total)
        self.phi_compound = np.where(self.phi_compound == 0, np.nan, self.phi_compound)
        self.idx_sections = idx_sections
        self.n_sec = n_sec

        self._separate_multi_layers()

        for k in range(0,self.n_sec):
            # repeat_lengths[k] describes the length of each section
            repeat_lengths[k] = self.idx_sections[k+1] - self.idx_sections[k]

        # Layers start at j=1
        # Each layer gets for all z-indeces (i) the lamb value of the section (k)
        for j in range(1,self.n_layer_max + 1):
            self.lamb_plot[j,:sum(repeat_lengths)] = np.repeat(self.lamb[j, 0:], repeat_lengths)
        # As some layers start in the section, now all values before the layer begins are set to nan
        for i in range(0,idx_max):
            self.lamb_plot[self.n_layer[i] + 1:,i] = np.nan

        

    def _separate_multi_layers(self):
        """
        Separates layers with multi_layer[j] > 1 into individual physical layers.
        Updates z, r, phi_wound, and t_wound arrays accordingly.
        """
        # Current number of layers before separation
        original_n_layer_max = max(self.n_layer)
        
        # Calculate the total number of layers after separation
        # self.multi_layer contains the number of sub-layers per j
        total_layers = sum(self.multi_layer[1:original_n_layer_max + 1])

        # Create temporary arrays to hold the separated layer data
        idx_max = len(self.z_i_cfrp)
        z_new = np.full((total_layers + 1, idx_max),np.nan)
        r_new = np.full((total_layers + 1, idx_max),np.nan)
        phi_wound_new = np.full((total_layers + 1, idx_max),np.nan)
        t_wound_new = np.full((total_layers + 1, idx_max),np.nan)

        # Create new arrays for lambda values
        lamb_new = np.full((total_layers + 1, self.lamb.shape[1]), np.nan)
        lamb_slippage_too_high_new = np.full((total_layers + 1, self.lamb_slippage_too_high.shape[1]), 
                                            self.manufacturing.mu + (self.optimisation.delta_lamb / 2))

        # Copy the base layer (j=0)
        z_new[0] = self.z[0]
        r_new[0] = self.r[0]
        lamb_new[0] = self.lamb[0]
        lamb_slippage_too_high_new[0] = self.lamb_slippage_too_high[0]
        
        # Track the index for new layers
        new_j = 1

        # Process each original layer
        for j in range(1, original_n_layer_max + 1):

            if self.multi_layer[j] == 1:
                z_new[new_j] = self.z[j]
                r_new[new_j] = self.r[j]
                phi_wound_new[new_j] = self.phi_wound[j]
                t_wound_new[new_j] = self.t_wound[j]
                lamb_new[new_j] = self.lamb[j]
                lamb_slippage_too_high_new[new_j] = self.lamb_slippage_too_high[j]
                new_j += 1
            else:

                for sub_j in range(self.multi_layer[j]):
                    phi_wound_new[new_j] = self.phi_wound[j]
                    t_wound_new[new_j] = self.t_wound[j] / self.multi_layer[j]
                    z_new[new_j], r_new[new_j] = self._outer_contour_array(z_new[new_j-1], r_new[new_j-1], t_wound_new[new_j], z_new[0], r_new[0])
                    lamb_new[new_j] = self.lamb[j]
                    lamb_slippage_too_high_new[new_j] = self.lamb_slippage_too_high[j]
                    new_j += 1
        
        # Update the vessel attributes
        self.z = z_new[:new_j]
        self.r = r_new[:new_j]
        self.phi_wound = phi_wound_new[:new_j]
        self.t_wound = t_wound_new[:new_j]
        self.lamb = lamb_new[:new_j]
        self.lamb_slippage_too_high = lamb_slippage_too_high_new[:new_j]
        self.multi_layer = np.ones(new_j, dtype=int)  # Reset multi_layer as all layers are now single
        self.n_layer_max = new_j - 1
        
        # Update n_layer array to reflect the new number of layers at each coordinate
        for i in range(len(self.n_layer)):
            # Count non-NaN values in phi_wound at this coordinate (excluding base layer j=0)
            self.n_layer[i] = np.sum(~np.isnan(self.phi_wound[1:, i]))


    # -------------------------------------------------------------------------
    # ply-wise volumes inside a given section set
    # -------------------------------------------------------------------------
    def _compute_section_ply_volumes(self, n_sections, section_boundaries):
        """
        Calculate the volume of every individual ply inside each section.

        Results are stored in self.section_ply_volumes with shape
        (n_sections, 2 * n_layer_max).  Values are in cm³.
        """

        logger.info(f'n_layer_max = {self.n_layer_max}, n_sections = {n_sections}')

        n_plys = self.n_layer_max * 2
        section_ply_volumes = np.full((n_sections, n_plys), np.nan)

        for j in range(1, self.n_layer_max + 1):
            # inner contour (outer surface of previous layer / liner)
            z_i = self.z[j - 1]
            r_i = self.r[j - 1]

            # outer contour of this layer
            z_o = self.z[j]
            r_o = self.r[j]

            # layer thickness distribution along z
            t_layer = self.t_wound[j]

            # mid-surface after first ply
            t_half = t_layer / 2
            z_mid, r_mid = self._outer_contour_array(
                z_i, r_i, t_half, self.z[0], self.r[0]
            )

            for k in range(n_sections):
                z_start = section_boundaries[k]
                z_end = section_boundaries[k + 1]
                mask = (z_i >= z_start) & (z_i <= z_end) & (~np.isnan(r_i))
                if not np.any(mask):
                    continue

                valid = mask & (~np.isnan(z_mid)) & (~np.isnan(r_mid)) & (~np.isnan(z_o)) & (~np.isnan(r_o)) & (r_mid > 0) & (r_o > 0)
                if not np.any(valid):
                    continue

                v1 = 2 * help_tools.volume_shell(
                    z_i[valid], r_i[valid], z_mid[valid], r_mid[valid]
                )
                v2 = 2 * help_tools.volume_shell(
                    z_mid[valid], r_mid[valid], z_o[valid], r_o[valid]
                )
                
                # logger.info(f'z_i[mask]: {z_i[mask]}, r_i[mask]: {r_i[mask]}, z_mid[mask]: {z_mid[mask]}, r_mid[mask]: {r_mid[mask]}, z_o[mask]: {z_o[mask]}, r_o[mask]: {r_o[mask]}')
                v1_cm3 = v1 / 1000
                v2_cm3 = v2 / 1000
                # logger.info(f'Sect {k}, Layer {j}: v1 = {v1_cm3:.3f} cm^3, v2 = {v2_cm3:.3f} cm^3')

                ply_idx = 2 * (j - 1)
                section_ply_volumes[k, ply_idx] = v1 # mm^3
                section_ply_volumes[k, ply_idx + 1] = v2 # mm^3

            # total_cfrp_volume = np.nansum(section_ply_volumes)

            # logger.info(f'Total CFRP volume = {total_cfrp_volume / 1000000:.3f} liters')

        # logger.info(f'control volume: design.vesselproperties.V_cfrp = {self.V_cfrp / 1000:.3f} liters')

        # logger.debug(f'section_ply_volumes shape: {section_ply_volumes.shape}')
        # logger.debug(f'section_ply_volumes: {section_ply_volumes}')

        return section_ply_volumes

    def _get_section_boundaries(self, n_sections: int, method: str = "bisection", n_layer_min: int = 3,):
        """
        Return section limits on the vessel axis.

        Parameters
        ----------
        n_sections : int
            Desired number of sections.
        method : str
            "bisection" reproduces the former recursive halving behaviour,
            "even" splits the full z-range evenly.

        Returns
        -------
        list[float]
            Sorted list with n_sections + 1 boundary coordinates.
        """
        z_min = float(np.min(self.z_interp))
        z_max = float(np.max(self.z_interp))

        if n_sections < 1:
            return [z_min, z_max]

        # First calculate boundaries according to the method
        if method == "even":
            boundaries = list(np.linspace(z_min, z_max, n_sections + 1))
        else:
            # bisection (legacy behaviour)
            boundaries = [None] * (n_sections + 1)
            boundaries[0] = z_min
            boundaries[-1] = z_max
            for i in range(1, n_sections):
                insert_pos = n_sections - i
                boundaries[insert_pos] = (boundaries[insert_pos + 1] + boundaries[0]) / 2

        # Check if first section has at least one position with n_layer_min layers using interpolated data
        first_section_mask = (self.z_interp >= boundaries[0]) & (
            self.z_interp <= boundaries[1]
        )
        
        if np.any(first_section_mask):
            # Count max layers in first section from interpolated data
            max_layers_first_section = 0
            for idx in np.where(first_section_mask)[0]:
                n_layers_at_idx = np.sum(~np.isnan(self.t_wound_interp[:, idx]))
                max_layers_first_section = max(max_layers_first_section, n_layers_at_idx)
        else:
            max_layers_first_section = 0

        if max_layers_first_section < n_layer_min:
            # Find the minimum z-coordinate where we have n_layer_min layers in interpolated data
            z_min_valid = None
            for idx in range(len(self.z_interp)):
                n_layers_at_idx = np.sum(~np.isnan(self.t_wound_interp[:, idx]))
                if n_layers_at_idx >= n_layer_min:
                    z_min_valid = float(self.z_interp[idx])
                    break
            
            if z_min_valid is None:
                raise ValueError(
                    f"No position along the vessel has {n_layer_min} or more layers"
                )
            
            # Extend the first section to include this position
            boundaries[1] = z_min_valid
            
            # Recalculate remaining boundaries for the rest of the vessel
            if n_sections > 1:
                remaining_z_min = z_min_valid
                remaining_z_max = z_max
                remaining_sections = n_sections - 1
                
                if method == "even":
                    # Evenly distribute remaining sections
                    remaining_boundaries = np.linspace(remaining_z_min, remaining_z_max, remaining_sections + 1)
                    boundaries[1:] = remaining_boundaries
                else:
                    # Bisection for remaining sections
                    temp_boundaries = [None] * (remaining_sections + 1)
                    temp_boundaries[0] = remaining_z_min
                    temp_boundaries[-1] = remaining_z_max
                    for i in range(1, remaining_sections):
                        insert_pos = remaining_sections - i
                        temp_boundaries[insert_pos] = (temp_boundaries[insert_pos + 1] + temp_boundaries[0]) / 2
                    boundaries[1:] = temp_boundaries
                                
        return boundaries
    
    def _select_section_coordinate(self, n_sections, section_boundaries, n_layer_min, z_selection_mode):
        """
        Pick one axial coordinate inside a section.

        Requirement: n_layer ≥ n_layer_min (wound layers, not plies)
        
        Parameters:
        -----------
        z_selection_mode : str
            "min" - coordinate with minimum t_wound/t_iso ratio
            "avg" - coordinate closest to average t_wound/t_iso ratio in section
            "mid" - coordinate in the middle of the section
        """
        coords: list[float] = []
        
        for k in range(n_sections):
            # Find interpolated positions within the section
            mask_section = (self.z_interp >= section_boundaries[k]) & (
                self.z_interp <= section_boundaries[k + 1]
            )
            
            if not np.any(mask_section):
                raise ValueError(
                    f"Section {k} contains no interpolated positions"
                )
            
            # Get indices of positions in the section
            indices_in_section = np.where(mask_section)[0]
            
            # Find positions with enough layers and valid thickness ratio
            valid_indices = []
            thickness_ratios = []
            
            for idx in indices_in_section:
                n_layers_at_idx = np.sum(~np.isnan(self.t_wound_interp[:, idx]))
                t_wound_total_at_idx = np.nansum(self.t_wound_interp[:, idx])
                t_iso_at_idx = np.interp(self.z_interp[idx], self.z_i_cfrp, self.t_iso)
                
                if n_layers_at_idx >= n_layer_min and t_iso_at_idx > 0:
                    valid_indices.append(idx)
                    thickness_ratios.append(t_wound_total_at_idx / t_iso_at_idx)
            
            if not valid_indices:
                raise ValueError(
                    f"Section {k} lacks coordinates with ≥{n_layer_min} layers"
                )
            
            if z_selection_mode == "avg":
                # Calculate average thickness ratio and find closest coordinate
                avg_ratio = np.mean(thickness_ratios)
                ratio_differences = np.abs(np.array(thickness_ratios) - avg_ratio)
                selected_idx = np.argmin(ratio_differences)
                selected_interp_idx = valid_indices[selected_idx]
            elif z_selection_mode == "min":  # default "min"
                # Select the index with minimum thickness ratio
                min_ratio_idx = np.argmin(thickness_ratios)
                selected_interp_idx = valid_indices[min_ratio_idx]
            elif z_selection_mode == "mid":
                # Find the coordinate closest to the middle of the section
                z_mid_section = (section_boundaries[k] + section_boundaries[k + 1]) / 2
                valid_z_coords = self.z_interp[valid_indices]
                z_differences = np.abs(valid_z_coords - z_mid_section)
                selected_idx = np.argmin(z_differences)
                selected_interp_idx = valid_indices[selected_idx]
            else:
                raise ValueError(f"Invalid z_selection_mode: {z_selection_mode}. "
                    "Use 'min', 'avg', or 'mid'.")
            
            selected_z = self.z_interp[selected_interp_idx]
            coords.append(float(selected_z))
        
        return coords

    def _get_analysis_layups_forces(self, z_analysis: list[float]):
        """
        Build ply-wise layup description and design forces for given
        axial positions.
        """
        z_analysis = sorted(z_analysis)
        n_coord = len(z_analysis)

        idx_z_all = [np.argmin(np.abs(z - self.z_interp)) for z in z_analysis]
        n_plys_max = max(
            2 * np.sum(~np.isnan(self.t_wound_interp[:, idx]), axis=0)
            for idx in idx_z_all
        )

        analysis_layups = np.full((n_coord, n_plys_max, 2), np.nan)
        design_forces = np.full((n_coord, 2), np.nan)
        t_iso_analysis = np.full(n_coord, np.nan)
        r_i_layups = np.full(n_coord, np.nan)

        for i_coord, idx_z in enumerate(idx_z_all):
            t = self.t_wound_interp[~np.isnan(self.t_wound_interp[:, idx_z]), idx_z]
            phi = (
                self.phi_wound_interp[~np.isnan(self.phi_wound_interp[:, idx_z]), idx_z]
                / pi
                * 180
            )

            t_iso_analysis[i_coord] = np.interp(
                z_analysis[i_coord], self.z_i_cfrp, self.t_iso
            )

            n_plies = len(phi) * 2

            if len(t) * 2 != n_plies:
                breakpoint()

            analysis_layups[i_coord, : n_plies : 2, 0] = phi
            analysis_layups[i_coord, 1 : n_plies : 2, 0] = -phi
            analysis_layups[i_coord, :n_plies, 1] = np.repeat(t / 2, 2)

            design_forces[i_coord, 0] = self.N_long_interp[idx_z]
            design_forces[i_coord, 1] = self.N_circ_interp[idx_z]

            r_i_layups[i_coord] = np.interp(
                z_analysis[i_coord], self.z_i_cfrp, self.r_i_cfrp
            )

        return analysis_layups, design_forces, t_iso_analysis, r_i_layups
