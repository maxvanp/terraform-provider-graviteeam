import com.fasterxml.jackson.core.util.DefaultPrettyPrinter;
import io.swagger.v3.jaxrs2.integration.JaxrsOpenApiContextBuilder;
import io.swagger.v3.oas.integration.SwaggerConfiguration;
import io.swagger.v3.oas.integration.api.OpenApiContext;
import io.swagger.v3.oas.models.OpenAPI;

import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.Set;

/**
 * Resolves the Management API OpenAPI document the same way Gravitee's
 * {@code generate-oas} Maven profile does: swagger-maven-plugin-jakarta scans
 * {@code io.gravitee.am.management.handlers.management.api.resources} with
 * pretty print and sorted output. {@code GraviteeApiDefinition} is discovered
 * as a {@code ReaderListener} on that classpath and finishes the document.
 */
public class GenerateOpenApi {
    public static void main(String[] args) throws Exception {
        if (args.length != 1) {
            System.err.println("usage: GenerateOpenApi <output.yaml>");
            System.exit(2);
        }
        SwaggerConfiguration config = new SwaggerConfiguration()
                .resourcePackages(Set.of("io.gravitee.am.management.handlers.management.api.resources"))
                .prettyPrint(true)
                .readAllResources(true)
                .sortOutput(true)
                .openAPI31(false)
                .convertToOpenAPI31(false);
        OpenApiContext context = new JaxrsOpenApiContextBuilder()
                .openApiConfiguration(config)
                .ctxId("gravitee-am-management-api-rest")
                .buildContext(true);
        OpenAPI openAPI = context.read();
        String yaml = context.getOutputYamlMapper()
                .writer(new DefaultPrettyPrinter())
                .writeValueAsString(openAPI);
        Files.writeString(Path.of(args[0]), yaml, StandardCharsets.UTF_8);
    }
}
