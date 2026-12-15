// Spring Modulith (Java / Kotlin) - Automated Package-by-Component Verification (Ch. 34 + ADP)
package com.example.app;

import org.junit.jupiter.api.Test;
import org.springframework.modulith.core.ApplicationModules;
import org.springframework.modulith.docs.Documenter;

class ModularStructureVerificationTest {

    private final ApplicationModules modules = ApplicationModules.of(Application.class);

    @Test
    void verifiesScreamingComponentBoundariesAndZeroCycles() {
        modules.verify();
    }

    @Test
    void generatesLivingComponentDocumentation() {
        new Documenter(modules)
            .writeModulesAsPlantUml()
            .writeIndividualModulesAsPlantUml();
    }
}
