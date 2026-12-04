import sys, os

import copy

import logging

from ... import DEBUG_MODE
from . import modelBase

import pyGrained.models.AdaptiveCG as proteinModel

class AdaptiveCG(modelBase):
    """
    {"author": "Pablo Ibáñez-Freire",
     "description":
     "AdaptiveCG (Adaptive Coarse-Grained) model for protein simulations. A chain is
      represented by one bead per `resolution` atoms, and the model is built from two
      independent choices.
      <p>
      The mapping places the beads in each chain. kmeans (the default) follows the CG
      mapping of [Monago2025]_ in its sharp limit, where it becomes a mass-weighted k-means:
      the converged bead is the mass centroid of its own Voronoi cell. neuralGas is the
      topology representing network of the shape-based coarse-grained model (SBCG) of
      [Arkhipov2006]_. In both, every atom then belongs to its nearest bead, and a bead sits
      at the centre of mass of its atoms.
      <p>
      The interactions are chosen apart for the bonds (bondsModel, harmonic, between beads
      of the same chain) and for the native contacts (nativeContactsModel, Morse wells,
      between beads of different chains):
      <p>
      - distance: every pair of beads closer than a cut-off, with a common strength
      <p>
      - alphaCarbonProjection: the pairs of beads joined by at least nMin pairs of alpha
        carbons closer than caCut, with strength K0*(n/n0)^alpha for the bonds and
        E0*(n/n0)^beta for the contacts, n being the number of those alpha carbon pairs
      <p>
      In both the equilibrium distance is the distance between the beads. Bonds are always
      intra-chain and native contacts always inter-chain, so the chain interfaces are the
      only part of the force field that carries the assembly energy.
      <p>
      The coarse-graining is done once per chain class and spread to the whole assembly.
      This model uses the [pyGrained]_ library to create the AdaptiveCG representation.
      ",
     "parameters":{
        "PDB":{"description":"Path to the input PDB file.",
               "type":"str"},
        "resolution":{"description":"Resolution of the coarse-graining, number of atoms per bead. The bead count of a chain is int(N/resolution)+1.",
                      "type":"float"},
        "mapping":{"description":"Bead mapping, with name kmeans or neuralGas and, for neuralGas, parameters steps, e0, eS, l0 and lS (defaults 0.3, 0.05, 0.2, 0.01).",
                   "type":"dict",
                   "default":{"name":"kmeans"}},
        "bondsModel":{"description":"Bonds within chains: distance (parameters enmCut and K; ENM is the former name) or alphaCarbonProjection (parameters caCut, K0, n0, alpha and nMin; defaults n0 1, alpha 1, nMin 1).",
                      "type":"dict"},
        "nativeContactsModel":{"description":"Morse contacts between chains: distance (parameters ncCut, epsilon, D and eps0; cutOff is the former name) or alphaCarbonProjection (parameters caCut, E0, n0, beta, nMin, D and eps0; defaults n0 1, beta 1, nMin 1, eps0 1).",
                               "type":"dict"},
        "minBeads":{"description":"Minimum number of beads per chain.",
                    "type":"int",
                    "default":1},
        "seed":{"description":"Seed of the mapping. The mapping is reproducible for a fixed seed.",
                "type":"int",
                "default":0},
        "centerInput":{"description":"If true, centers the input structure.",
                       "type":"bool",
                       "default":true},
        "SASA":{"description":"If true, calculates the Solvent Accessible Surface Area.",
                "type":"bool",
                "default":false},
        "aggregateChains":{"description":"If true, treats multiple chains as a single entity.",
                           "type":"bool",
                           "default":true}
     },
     "example":"
         {
            \"type\":\"AdaptiveCG\",
            \"parameters\":{
                \"PDB\":\"capsid.pdb\",
                \"resolution\":250,
                \"mapping\":{\"name\":\"kmeans\"},
                \"bondsModel\":{\"name\":\"alphaCarbonProjection\",
                                \"parameters\":{\"caCut\":10.0,\"K0\":4.0,\"n0\":30,\"alpha\":1.0}},
                \"nativeContactsModel\":{\"name\":\"alphaCarbonProjection\",
                                         \"parameters\":{\"caCut\":8.0,\"E0\":3.0,\"n0\":10,\"beta\":1.0,
                                                         \"D\":1.0}}
            }
         }
        ",
     "references":[
         ".. [Arkhipov2006] Arkhipov, A., Freddolino, P. L., & Schulten, K. (2006). Stability and dynamics of virus capsids described by coarse-grained modeling. Structure, 14(12), 1767-1777.",
         ".. [Monago2025] Monago, C., de la Torre, J. A., Delgado-Buscalioni, R., & Espanol, P. (2025). Unraveling internal friction in a coarse-grained protein model. The Journal of Chemical Physics, 162(11), 114115.",
         ".. [pyGrained] https://github.com/PabloIbannez/pyGrained"
     ]
    }
    """

    availableParameters = {"PDB",
                           "resolution",
                           "minBeads","seed",
                           "mapping",
                           "bondsModel","nativeContactsModel",
                           "centerInput",
                           "SASA",
                           "aggregateChains",
                           "additionalExclusions"}
    requiredParameters  = {"PDB","resolution","bondsModel","nativeContactsModel"}
    definedSelections   = set()

    def __init__(self,name,**params):
        super().__init__(_type = self.__class__.__name__,
                         _name= name,
                         availableParameters = self.availableParameters,
                         requiredParameters  = self.requiredParameters,
                         definedSelections   = self.definedSelections,
                         **params)

        ############################################################
        ######################  Set up model  ######################
        ############################################################

        #No PDB ID download is accepted. The model is meant for assemblies large
        #enough that the structure is prepared beforehand.

        if params["PDB"].split(".")[-1] not in ["pdb","pqr"]:
            raise Exception("PDB parameter must be a path to a .pdb or .pqr file.")

        inputPDBfilePath = params["PDB"]

        adaptiveParams = {"SASA":params.get("SASA",False),
                          "centerInput":params.get("centerInput",True),
                          "aggregateChains":params.get("aggregateChains",True),
                          "parameters": copy.deepcopy(params),
                          "additionalExclusions": params.get("additionalExclusions",False)}

        adaptive = proteinModel.AdaptiveCG(name = name,
                                           inputPDBfilePath = inputPDBfilePath,
                                           params = adaptiveParams,
                                           debug = DEBUG_MODE)

        ########################################################

        types = self.getTypes()
        modelTypes = adaptive.getTypes()

        for _,t in modelTypes.items():
            types.addType(**t)

        self.setState(adaptive.getState())
        self.setStructure(adaptive.getStructure())
        self.setForceField(adaptive.getForceField())


    def processSelection(self,selectionType,selectionOptions):
        return None
