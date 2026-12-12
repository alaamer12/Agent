// ArchUnit (Java) - Robert C. Martin Part IV Component Metrics (Ca, Ce, I, A, D) + Herbert Dowalil Visibility
// Combines Ch. 14 Main Sequence monitoring with Ch. 34 Encapsulation visibility checks.
package com.example.app.architecture;

import com.tngtech.archunit.core.domain.JavaClasses;
import com.tngtech.archunit.core.domain.JavaPackage;
import com.tngtech.archunit.core.importer.ClassFileImporter;
import com.tngtech.archunit.library.metrics.ArchitectureMetrics;
import com.tngtech.archunit.library.metrics.ComponentDependencyMetrics;
import com.tngtech.archunit.library.metrics.MetricsComponents;
import com.tngtech.archunit.library.metrics.VisibilityMetrics;
import org.junit.jupiter.api.Test;

import java.util.Set;

import static com.tngtech.archunit.library.dependencies.SlicesRuleDefinition.slices;
import static org.junit.jupiter.api.Assertions.assertTrue;

class ComponentMetricsArchitectureTest {

    private final JavaClasses classes = new ClassFileImporter().importPackages("com.example.app");

    @Test
    void enforceAcyclicComponentGraph_ADP() {
        slices().matching("com.example.app.(*)..").should().beFreeOfCycles().check(classes);
    }

    @Test
    void auditMainSequenceDistanceAndDowalilVisibility_SDP_SAP() {
        Set<JavaPackage> subpackages = classes.getPackage("com.example.app").getSubpackages();
        MetricsComponents<JavaClasses> components = MetricsComponents.fromPackages(subpackages);

        ComponentDependencyMetrics martin = ArchitectureMetrics.componentDependencyMetrics(components);
        VisibilityMetrics dowalil = ArchitectureMetrics.visibilityMetrics(components);

        for (JavaPackage pkg : subpackages) {
            String id = pkg.getName();
            if (id.endsWith(".shared") || id.endsWith(".main")) continue;
            double d = martin.getNormalizedDistanceFromMainSequence(id);
            double rve = dowalil.getRelativeVisibility(id);
            assertTrue(d < 0.70, () -> "Component " + id + " drifted into Zone of Pain/Uselessness (D=" + d + ")");
            assertTrue(rve < 0.50, () -> "Component " + id + " over-exposes internals (Ch. 34 Relative Visibility=" + rve + ")");
        }
    }
}
